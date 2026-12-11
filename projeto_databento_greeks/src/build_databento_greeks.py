# --------------------------------------------------------------------------------
# Título:       Pipeline Quantitativo de Exposições Históricas de Opções (SPY)
# Descrição:    Extrai exclusivamente o schema 'statistics' do OPRA via Databento
#               (Open Interest + Settlement/Close Price com mapeamento OCC),
#               calcula a Volatilidade Implícita (IV) e as exposições agregadas
#               (Net GEX, Net DEX, Net VEX, Net Vanna, Net Charm, Gamma Flip,
#               Call Wall, Put Wall e IV ATM) e atualiza o CSV histórico.
# Versão Atual: 1.4.0
# Data:         11/12/2026
# --------------------------------------------------------------------------------
# Histórico de Versões:
# - v1.0.0 (11/12/2026): Estrutura inicial com download sequencial OPRA,
#                        trava de custo (metadata.get_cost) e cálculo de IV
#                        via scipy.optimize.brentq.
# - v1.1.0 (11/12/2026): Adicionado tratamento de exceção (EmptyDataError) na
#                        leitura incremental de arquivos CSV vazios.
# - v1.2.0 (11/12/2026): Otimização de performance com downloads paralelos
#                        (ThreadPoolExecutor) e cálculo vetorial de IV.
# - v1.3.0 (11/12/2026): Remoção do schema 'definition' via extração OCC.
# - v1.4.0 (11/12/2026): Remoção do schema 'ohlcv-1d' (US$ 600/GB), usando
#                        apenas 'statistics' (US$ 11/GB) para OI e preço,
#                        correção do .sum().abs() e checagem de dataset_range.
# --------------------------------------------------------------------------------

from datetime import datetime, timedelta, timezone
import os
import databento as db
import numpy as np
import pandas as pd
from scipy.stats import norm
import yfinance as yf

API_KEY = os.environ.get("DATABENTO_API_KEY")
DAYS_BACK = int(os.environ.get("DAYS_BACK", "1"))
MAX_COST_USD = 0.25  # Agora cada dia custa ~US$ 0.03 a US$ 0.05!
CSV_PATH = os.path.join("data", "spy_greeks_history.csv")


def parse_occ_symbols(symbols: pd.Series) -> pd.DataFrame:
    s = symbols.astype(str).str.strip()
    tail = s.str[-15:]
    exp = pd.to_datetime(tail.str[:6], format="%y%m%d", errors="coerce")
    opt_type = tail.str[6:7]
    strike = pd.to_numeric(tail.str[7:], errors="coerce") / 1000.0
    return pd.DataFrame(
        {"expiration": exp, "instrument_class": opt_type, "strike_price": strike},
        index=symbols.index,
    )


def fetch_opra_statistics(client: db.Historical, day_str: str):
    next_day = (pd.to_datetime(day_str) + timedelta(days=1)).strftime("%Y-%m-%d")
    cost = client.metadata.get_cost(
        dataset="OPRA.PILLAR",
        symbols=["SPY.OPT"],
        stype_in="parent",
        schema="statistics",
        start=day_str,
        end=next_day,
    )
    print(f"[{day_str}] Custo estimado (statistics): US$ {cost:.4f}", flush=True)
    if cost > MAX_COST_USD:
        raise RuntimeError(f"Abortado: custo US$ {cost:.4f} excede trava de US$ {MAX_COST_USD:.2f}.")

    data = client.timeseries.get_range(
        dataset="OPRA.PILLAR",
        symbols=["SPY.OPT"],
        stype_in="parent",
        schema="statistics",
        start=day_str,
        end=next_day,
    )
    return data.to_df(map_symbols=True).reset_index()

def vectorized_iv(prices, S, K, T, r, is_call, max_iter=12, tol=1e-5):
    sigma = np.full_like(prices, 0.25, dtype=np.float64)
    sqrtT = np.sqrt(T)
    exp_rT = np.exp(-r * T)

    for _ in range(max_iter):
        d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * sqrtT)
        d2 = d1 - sigma * sqrtT
        bs_px = np.where(
            is_call,
            S * norm.cdf(d1) - K * exp_rT * norm.cdf(d2),
            K * exp_rT * norm.cdf(-d2) - S * norm.cdf(-d1),
        )
        vega = S * norm.pdf(d1) * sqrtT
        diff = bs_px - prices
        if np.all(np.abs(diff) < tol):
            break
        vega_safe = np.where(vega < 1e-8, 1e-8, vega)
        sigma = np.clip(sigma - diff / vega_safe, 1e-4, 5.0)

    return np.where(np.abs(diff) < 0.05, sigma, np.nan)


def process_day(client: db.Historical, day_str: str, spot_price: float):
    df_stats = fetch_opra_statistics(client, day_str)
    if df_stats.empty:
        print(f"[{day_str}] Sem registros no schema statistics.", flush=True)
        return None

    # stat_type == 9: Open Interest | stat_type in (3, 11, 1): Settlement / Close / Opening price
    oi = (
        df_stats[df_stats["stat_type"] == 9][["symbol", "quantity"]]
        .dropna(subset=["quantity"])
        .drop_duplicates("symbol", keep="last")
        .rename(columns={"quantity": "oi"})
    )

    # Prioriza Settlement (3) ou Close (11) na coluna 'price'
    px_df = df_stats[df_stats["stat_type"].isin([3, 11]) & (df_stats["price"] > 0)].copy()
    px_df["prio"] = np.where(px_df["stat_type"] == 3, 1, 2)
    px = (
        px_df.sort_values("prio")
        .drop_duplicates("symbol", keep="first")[["symbol", "price"]]
        .rename(columns={"price": "opt_price"})
    )

    df = oi.merge(px, on="symbol")
    parsed = parse_occ_symbols(df["symbol"])
    df = pd.concat([df, parsed], axis=1)

    df["T"] = (df["expiration"] - pd.to_datetime(day_str)).dt.days / 365.0
    df = df[
        (df["oi"] > 0)
        & (df["opt_price"] > 0.01)
        & (df["T"] > 0)
        & (df["T"] <= 1.0)
        & (df["instrument_class"].isin(["C", "P"]))
    ].copy()

    if df.empty:
        print(f"[{day_str}] Nenhum contrato válido após filtros.", flush=True)
        return None

    r = 0.045
    S = float(spot_price)
    K = df["strike_price"].values.astype(np.float64)
    T = df["T"].values.astype(np.float64)
    P = df["opt_price"].values.astype(np.float64)
    is_call = df["instrument_class"].values == "C"

    intrinsic = np.where(is_call, np.maximum(0.0, S - K), np.maximum(0.0, K - S))
    valid = P > intrinsic + 1e-3
    df, K, T, P, is_call = (
        df[valid].copy(),
        K[valid],
        T[valid],
        P[valid],
        is_call[valid],
    )

    sig = vectorized_iv(P, S, K, T, r, is_call)
    ok = ~np.isnan(sig)
    df, K, T, sig, is_call = (
        df[ok].copy(),
        K[ok],
        T[ok],
        sig[ok],
        is_call[ok],
    )
    df["iv"] = sig

    sqrtT = np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * sig**2) * T) / (sig * sqrtT)
    d2 = d1 - sig * sqrtT
    pdf_d1 = norm.pdf(d1)
    sign = np.where(is_call, 1.0, -1.0)
    oi_mult = df["oi"].values * 100.0

    delta = np.where(is_call, norm.cdf(d1), norm.cdf(d1) - 1.0)
    gamma = pdf_d1 / (S * sig * sqrtT)
    vega = S * pdf_d1 * sqrtT / 100.0
    vanna = -pdf_d1 * d2 / sig
    charm = -pdf_d1 * (2 * r * T - d2 * sig * sqrtT) / (2 * T * sig * sqrtT)

    df["gex"] = gamma * oi_mult * (S**2) * 0.01 * sign
    df["dex"] = delta * oi_mult * S
    df["vex"] = vega * oi_mult * sign
    df["vanna_exp"] = vanna * oi_mult * S * sign
    df["charm_exp"] = charm * oi_mult * S

    calls = df[is_call].groupby("strike_price")["gex"].sum()
    puts = df[~is_call].groupby("strike_price")["gex"].sum().abs()
    call_wall = calls.idxmax() if not calls.empty else S
    put_wall = puts.idxmax() if not puts.empty else S

    cum_gex = df.groupby("strike_price")["gex"].sum().sort_index().cumsum()
    gamma_flip = cum_gex.abs().idxmin() if not cum_gex.empty else S

    atm_df = df[(df["strike_price"] - S).abs() <= 2.0]
    iv_atm = atm_df["iv"].mean() if not atm_df.empty else np.nanmedian(sig)

    print(
        f"[{day_str}] OK -> GEX: {df['gex'].sum()/1e9:.2f}B | Call: {call_wall} | Put: {put_wall}",
        flush=True,
    )
    return {
        "date": day_str,
        "spot": round(S, 2),
        "net_gex_bi": round(df["gex"].sum() / 1e9, 4),
        "net_dex_bi": round(df["dex"].sum() / 1e9, 4),
        "net_vex_mi": round(df["vex"].sum() / 1e6, 4),
        "net_vanna_bi": round(df["vanna_exp"].sum() / 1e9, 4),
        "net_charm_bi": round(df["charm_exp"].sum() / 1e9, 4),
        "gamma_flip": round(float(gamma_flip), 2),
        "call_wall": round(float(call_wall), 2),
        "put_wall": round(float(put_wall), 2),
        "iv_atm": round(float(iv_atm) * 100, 2),
    }

def main():
    if not API_KEY:
        raise ValueError("Variável DATABENTO_API_KEY não configurada.")

    client = db.Historical(API_KEY)
    ds_range = client.metadata.get_dataset_range("OPRA.PILLAR")
    max_avail_date = pd.to_datetime(ds_range["end"]).date() - timedelta(days=1)
    print(f"Última data consolidada no OPRA.PILLAR: {max_avail_date}", flush=True)

    start_dt = max_avail_date - timedelta(days=DAYS_BACK + 5)
    spy_hist = yf.download(
        "SPY",
        start=start_dt.strftime("%Y-%m-%d"),
        end=(max_avail_date + timedelta(days=1)).strftime("%Y-%m-%d"),
        progress=False,
    )
    if spy_hist.empty:
        print("Sem pregões encontrados.", flush=True)
        return

    spy_close = spy_hist["Close"].squeeze()
    valid_days = [
        d.strftime("%Y-%m-%d")
        for d in spy_close.index
        if d.date() <= max_avail_date
    ][-DAYS_BACK:]

    try:
        existing_df = pd.read_csv(CSV_PATH)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        existing_df = pd.DataFrame()

    processed_dates = (
        set(existing_df["date"].astype(str)) if not existing_df.empty else set()
    )

    new_rows = []
    for day_str in valid_days:
        if day_str in processed_dates:
            print(f"[{day_str}] Já no CSV. Pulando...", flush=True)
            continue
        try:
            row = process_day(client, day_str, float(spy_close.loc[day_str]))
            if row:
                new_rows.append(row)
        except Exception as e:
            print(f"[{day_str}] Erro: {e}", flush=True)

    if new_rows:
        os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
        out_df = pd.concat(
            [existing_df, pd.DataFrame(new_rows)], ignore_index=True
        )
        out_df = out_df.sort_values("date").drop_duplicates("date")
        out_df.to_csv(CSV_PATH, index=False)
        print(f"CSV atualizado com {len(new_rows)} dia(s).", flush=True)


if __name__ == "__main__":
    main()