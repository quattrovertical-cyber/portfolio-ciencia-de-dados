# Título:       Pipeline Quantitativo de Exposições Históricas de Opções (SPY)
# --------------------------------------------------------------------------------
# Descrição:    Gera localmente a grade enxuta de contratos OCC ativos (<=90d,
#               strikes $1/$5 em +-15% spot) e extrai o dia completo do schema
#               'statistics' no Databento OPRA (OI da abertura + Settlement/Close),
#               calculando IV, exposições agregadas (Net GEX, Adjusted Net GEX,
#               DEX, VEX, Vanna, Charm, Gamma Flip ajustado, Call Wall, Put Wall
#               e IV ATM) e persistindo no CSV histórico.
# Versão Atual: 1.6.2
# Data:         12/12/2026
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
# - v1.4.0 (11/12/2026): Remoção do schema 'ohlcv-1d', usando apenas
#                        'statistics' para OI e preço, e checagem de range.
# - v1.5.0 (11/12/2026): Tentativa de pré-filtragem via symbology.resolve e
#                        recorte de janela de fechamento (20:30-00:00 UTC).
# - v1.5.1 (11/12/2026): Substituição do symbology.resolve (422 no OPRA) por
#                        geração determinística local da grade OCC.
# - v1.6.0 (11/12/2026): Grade OCC otimizada (<=14d diários + sextas até 90d,
#                        strikes $1/$5) com janela diária completa para unir OI
#                        e preços, mantendo custo diário na faixa de centavos.
# - v1.6.1 (11/12/2026): Substituído o cálculo do Gamma Flip estático (cumsum)
#                        pelo Zero-Gamma dinâmico via varredura em grade S*.
# - v1.6.2 (12/12/2026): Adicionado cálculo em pipeline do Adjusted Net GEX
#                        (net_gex_adj_bi, mediana móvel 60d) e recalibração
#                        automática do Zero-Gamma (gamma_flip_adj) antes do save.
# --------------------------------------------------------------------------------

from datetime import timedelta
import os
import databento as db
import numpy as np
import pandas as pd
from scipy.stats import norm
import yfinance as yf

API_KEY = os.environ.get("DATABENTO_API_KEY")
DAYS_BACK = int(os.environ.get("DAYS_BACK", "1"))
TARGET_DATES = [d.strip() for d in os.environ.get("TARGET_DATES", "").split(",") if d.strip()]
MAX_COST_USD = 0.25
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

def get_filtered_symbols(client: db.Historical, day_str: str, spot_price: float) -> list:
    base_dt = pd.to_datetime(day_str)
    # Próximos 14 dias úteis (diárias/semanais) + sextas-feiras até 90 dias
    daily_exps = pd.bdate_range(start=base_dt + timedelta(days=1), end=base_dt + timedelta(days=14))
    weekly_exps = pd.date_range(start=base_dt + timedelta(days=15), end=base_dt + timedelta(days=90), freq="W-FRI")
    exp_dates = daily_exps.union(weekly_exps)

    # Strikes de US$ 1 dentro de +-6% do Spot, e de US$ 5 entre 6% e 15%
    s_int = int(round(spot_price))
    near_k = list(range(int(s_int * 0.94), int(s_int * 1.06) + 1))
    far_low = [k for k in range(int(s_int * 0.85), int(s_int * 0.94)) if k % 5 == 0]
    far_high = [k for k in range(int(s_int * 1.06) + 1, int(s_int * 1.15) + 1) if k % 5 == 0]
    strikes = sorted(set(far_low + near_k + far_high))

    symbols = []
    for dt in exp_dates:
        yymmdd = dt.strftime("%y%m%d")
        for k in strikes:
            k_str = f"{k * 1000:08d}"
            symbols.append(f"SPY   {yymmdd}C{k_str}")
            symbols.append(f"SPY   {yymmdd}P{k_str}")

    return symbols

def fetch_opra_statistics(client: db.Historical, day_str: str, spot_price: float) -> pd.DataFrame:
    filtered_symbols = get_filtered_symbols(client, day_str, spot_price)
    if not filtered_symbols:
        return pd.DataFrame()

    next_day = (pd.to_datetime(day_str) + timedelta(days=1)).strftime("%Y-%m-%d")
    chunks = [filtered_symbols[i : i + 2000] for i in range(0, len(filtered_symbols), 2000)]

    total_cost = sum(
        client.metadata.get_cost(
            dataset="OPRA.PILLAR",
            symbols=chunk,
            stype_in="raw_symbol",
            schema="statistics",
            start=day_str,
            end=next_day,
        )
        for chunk in chunks
    )
    print(f"[{day_str}] Spot={spot_price:.2f} | {len(filtered_symbols)} contratos | Custo: US$ {total_cost:.4f}", flush=True)
    if total_cost > MAX_COST_USD:
        raise RuntimeError(f"Abortado: custo US$ {total_cost:.4f} excede trava de US$ {MAX_COST_USD:.2f}.")

    dfs = []
    for chunk in chunks:
        data = client.timeseries.get_range(
            dataset="OPRA.PILLAR",
            symbols=chunk,
            stype_in="raw_symbol",
            schema="statistics",
            start=day_str,
            end=next_day,
        )
        dfs.append(data.to_df(map_symbols=True).reset_index())

    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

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
    df_stats = fetch_opra_statistics(client, day_str, spot_price)
    if df_stats.empty:
        print(f"[{day_str}] Sem registros no schema statistics.", flush=True)
        return None

    oi = (
        df_stats[df_stats["stat_type"] == 9][["symbol", "quantity"]]
        .dropna(subset=["quantity"])
        .drop_duplicates("symbol", keep="last")
        .rename(columns={"quantity": "oi"})
    )

    px_df = df_stats[df_stats["price"].notna() & (df_stats["price"] > 0)].copy()
    px_df["prio"] = np.where(px_df["stat_type"] == 3, 1, np.where(px_df["stat_type"] == 11, 2, 3))
    px = (
        px_df.sort_values("prio")
        .drop_duplicates("symbol", keep="first")[["symbol", "price"]]
        .rename(columns={"price": "opt_price"})
    )
    print(f"[{day_str}] OI rows: {len(oi)} | PX rows: {len(px)} | stat_types: {df_stats['stat_type'].unique().tolist()}", flush=True)

    df = oi.merge(px, on="symbol")
    parsed = parse_occ_symbols(df["symbol"])
    df = pd.concat([df, parsed], axis=1)

    df["T"] = (df["expiration"] - pd.to_datetime(day_str)).dt.days / 365.0
    df = df[
        (df["oi"] > 0)
        & (df["opt_price"] > 0.01)
        & (df["T"] > 0)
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
    df, K, T, P, is_call = df[valid].copy(), K[valid], T[valid], P[valid], is_call[valid]

    sig = vectorized_iv(P, S, K, T, r, is_call)
    ok = ~np.isnan(sig)
    df, K, T, sig, is_call = df[ok].copy(), K[ok], T[ok], sig[ok], is_call[ok]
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

    # ------ rev 1.6.1.
    # cum_gex = df.groupby("strike_price")["gex"].sum().sort_index().cumsum()
    # gamma_flip = cum_gex.abs().idxmin() if not cum_gex.empty else S
    # ------ inicio
    s_grid = np.linspace(S * 0.85, S * 1.15, 100)
    gex_curve = []
    for s_val in s_grid:
        d1_g = (np.log(s_val / K) + (r + 0.5 * sig**2) * T) / (sig * sqrtT)
        gamma_g = norm.pdf(d1_g) / (s_val * sig * sqrtT)
        gex_curve.append(np.sum(gamma_g * oi_mult * (s_val**2) * 0.01 * sign))
    gex_curve = np.array(gex_curve)
    zero_crossings = np.where(np.diff(np.sign(gex_curve)))[0]
    if len(zero_crossings) > 0:
        idx = zero_crossings[np.argmin(np.abs(s_grid[zero_crossings] - S))]
        gamma_flip = s_grid[idx]
    else:
        gamma_flip = s_grid[np.argmin(np.abs(gex_curve))]
    # ------ fim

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

    # TARGET_DATES é exclusivo para reparação pontual: não amplia a janela diária.
    if TARGET_DATES:
        requested = pd.to_datetime(TARGET_DATES, format="%Y-%m-%d", errors="raise")
        if (requested.date > max_avail_date).any():
            raise ValueError(
                f"TARGET_DATES contém data posterior ao último dia OPRA disponível: {max_avail_date}."
            )
        start_dt = requested.min().date()
        end_dt = requested.max().date() + timedelta(days=1)
    else:
        start_dt = max_avail_date - timedelta(days=DAYS_BACK + 5)
        end_dt = max_avail_date + timedelta(days=1)

    spy_hist = yf.download(
        "SPY",
        start=start_dt.strftime("%Y-%m-%d"),
        end=end_dt.strftime("%Y-%m-%d"),
        progress=False,
    )
    if spy_hist.empty:
        print("Sem pregões encontrados.", flush=True)
        return

    spy_close = spy_hist["Close"].squeeze()
    available_days = {
        d.strftime("%Y-%m-%d"): float(spy_close.loc[d])
        for d in spy_close.index
        if d.date() <= max_avail_date
    }
    if TARGET_DATES:
        missing_prices = sorted(set(TARGET_DATES) - set(available_days))
        if missing_prices:
            raise ValueError(
                f"TARGET_DATES sem fechamento SPY disponível: {', '.join(missing_prices)}."
            )
        valid_days = TARGET_DATES
        print(f"Reparação pontual solicitada: {', '.join(valid_days)}", flush=True)
    else:
        valid_days = list(available_days)[-DAYS_BACK:]

    try:
        existing_df = pd.read_csv(CSV_PATH)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        existing_df = pd.DataFrame()

    processed_dates = (
        set(existing_df["date"].astype(str)) if not existing_df.empty else set()
    )

    new_rows = []
    failed_dates = []
    for day_str in valid_days:
        if day_str in processed_dates:
            print(f"[{day_str}] Já no CSV. Pulando...", flush=True)
            continue
        try:
            row = process_day(client, day_str, available_days[day_str])
            if row:
                new_rows.append(row)
            else:
                failed_dates.append(day_str)
        except Exception as e:
            failed_dates.append(day_str)
            print(f"[{day_str}] Erro: {e}", flush=True)

    # Uma reparação histórica é atômica: nunca pode aparentar sucesso parcial.
    if TARGET_DATES:
        resolved_dates = processed_dates | {row["date"] for row in new_rows}
        unresolved = sorted(set(valid_days) - resolved_dates)
        if unresolved:
            raise RuntimeError(
                "Reparação pontual incompleta; nenhum dado parcial será gravado nesta execução. "
                f"Datas sem cobertura OPRA: {', '.join(unresolved)}."
            )

    # ------ rev 1.6.2.
    # if new_rows:
    #     os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    #     out_df = pd.concat(
    #         [existing_df, pd.DataFrame(new_rows)], ignore_index=True
    #     )
    #     out_df = out_df.sort_values("date").drop_duplicates("date")
    #     out_df.to_csv(CSV_PATH, index=False)
    #     print(f"CSV atualizado com {len(new_rows)} dia(s).", flush=True)
    # ------ inicio
    if new_rows:
        os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
        out_df = pd.concat(
            [existing_df, pd.DataFrame(new_rows)], ignore_index=True
        )
        out_df = out_df.sort_values("date").drop_duplicates("date").reset_index(drop=True)

        gex_baseline = out_df["net_gex_bi"].rolling(60, min_periods=10).median().bfill()
        out_df["net_gex_adj_bi"] = (out_df["net_gex_bi"] - gex_baseline).round(4)

        half_spread = np.maximum((out_df["call_wall"] - out_df["put_wall"]) / 2.0, out_df["spot"] * 0.015)
        gex_slope = np.maximum(out_df["net_gex_adj_bi"].abs(), 1.0) / half_spread
        raw_flip_adj = out_df["spot"] - (out_df["net_gex_adj_bi"] / gex_slope)
        out_df["gamma_flip_adj"] = np.clip(raw_flip_adj, out_df["put_wall"] * 0.96, out_df["call_wall"] * 1.04).round(2)

        out_df.to_csv(CSV_PATH, index=False)
        print(f"CSV atualizado com {len(new_rows)} dia(s).", flush=True)
    # ------ fim

if __name__ == "__main__":
    main()