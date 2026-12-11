# --------------------------------------------------------------------------------
# Título:       Pipeline Quantitativo de Exposições Históricas de Opções (SPY)
# Descrição:    Extrai dados consolidados do OPRA via Databento (definition,
#               ohlcv-1d e statistics/open_interest), calcula a Volatilidade
#               Implícita (IV) e as exposições agregadas (Net GEX, Net DEX,
#               Net VEX, Net Vanna, Net Charm, Gamma Flip, Call Wall, Put Wall
#               e IV ATM) e atualiza incrementalmente o CSV histórico.
# Versão Atual: 1.2.0
# Data:         11/12/2026
# -------------------------------------------------------------------------------
# Histórico de Versões:
# - v1.0.0 (11/12/2026): Estrutura inicial com download sequencial OPRA,
#                        trava de custo (metadata.get_cost) e cálculo de IV
#                        via scipy.optimize.brentq.
# - v1.1.0 (11/12/2026): Adicionado tratamento de exceção (EmptyDataError) na
#                        leitura incremental de arquivos CSV vazios.
# - v1.2.0 (11/12/2026): Otimização de performance com downloads paralelos
#                        (ThreadPoolExecutor), processamento multi-pregão
#                        (ProcessPoolExecutor) e cálculo vetorial de IV via
#                        Newton-Raphson em NumPy.
# --------------------------------------------------------------------------------

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
import databento as db
import numpy as np
import pandas as pd
from scipy.stats import norm
import yfinance as yf

API_KEY = os.environ.get("DATABENTO_API_KEY")
DAYS_BACK = int(os.environ.get("DAYS_BACK", "1"))
MAX_COST_USD = 2.00
CSV_PATH = os.path.join("data", "spy_greeks_history.csv")


def fetch_single_schema(args):
    day_str, next_day, schema = args
    client = db.Historical(API_KEY)
    cost = client.metadata.get_cost(
        dataset="OPRA.PILLAR",
        symbols=["SPY.OPT"],
        stype_in="parent",
        schema=schema,
        start=day_str,
        end=next_day,
    )
    if cost > MAX_COST_USD / 3:
        raise RuntimeError(
            f"[{day_str}|{schema}] Custo US$ {cost:.2f} excede limite!"
        )
    data = client.timeseries.get_range(
        dataset="OPRA.PILLAR",
        symbols=["SPY.OPT"],
        stype_in="parent",
        schema=schema,
        start=day_str,
        end=next_day,
    )
    return schema, cost, data.to_df().reset_index()


def fetch_opra_day_parallel(day_str: str):
    next_day = (pd.to_datetime(day_str) + timedelta(days=1)).strftime("%Y-%m-%d")
    schemas = ["definition", "ohlcv-1d", "statistics"]
    tasks = [(day_str, next_day, s) for s in schemas]

    dfs = {}
    total_cost = 0.0
    # 3 workers simultâneos baixando definition, ohlcv-1d e statistics ao mesmo tempo
    with ThreadPoolExecutor(max_workers=3) as executor:
        for schema, cost, df in executor.map(fetch_single_schema, tasks):
            dfs[schema] = df
            total_cost += cost

    print(f"[{day_str}] Download paralelo concluído | Custo: US$ {total_cost:.4f}")
    return dfs["definition"], dfs["ohlcv-1d"], dfs["statistics"]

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

    # Descarta valores que não convergiram
    sigma = np.where(np.abs(diff) < 0.05, sigma, np.nan)
    return sigma


def process_day_worker(task):
    day_str, spot_price = task
    try:
        df_def, df_ohlcv, df_stats = fetch_opra_day_parallel(day_str)
        if df_stats.empty or df_ohlcv.empty:
            print(f"[{day_str}] Dados OPRA ainda não consolidados.")
            return None

        oi = df_stats[df_stats["stat_type"] == 9][
            ["instrument_id", "quantity"]
        ].rename(columns={"quantity": "oi"})
        px = df_ohlcv[["instrument_id", "close"]].rename(
            columns={"close": "opt_price"}
        )
        meta = df_def[
            ["instrument_id", "strike_price", "expiration", "instrument_class"]
        ].drop_duplicates("instrument_id")

        df = meta.merge(oi, on="instrument_id").merge(px, on="instrument_id")
        df["T"] = (
            pd.to_datetime(df["expiration"]).dt.tz_localize(None)
            - pd.to_datetime(day_str)
        ).dt.days / 365.0
        df = df[
            (df["oi"] > 0)
            & (df["opt_price"] > 0.01)
            & (df["T"] > 0)
            & (df["T"] <= 1.0)
        ].copy()
        df = df[df["instrument_class"].isin(["C", "P"])].copy()

        r = 0.045
        S = float(spot_price)
        K = df["strike_price"].values.astype(np.float64)
        T = df["T"].values.astype(np.float64)
        P = df["opt_price"].values.astype(np.float64)
        is_call = df["instrument_class"].values == "C"

        # Filtra preços abaixo do valor intrínseco antes de calcular IV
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
        puts = df[~is_call].groupby("strike_price")["gex"].abs().sum()
        call_wall = calls.idxmax() if not calls.empty else S
        put_wall = puts.idxmax() if not puts.empty else S

        cum_gex = df.groupby("strike_price")["gex"].sum().sort_index().cumsum()
        gamma_flip = cum_gex.abs().idxmin() if not cum_gex.empty else S

        atm_df = df[(df["strike_price"] - S).abs() <= 2.0]
        iv_atm = atm_df["iv"].mean() if not atm_df.empty else np.nanmedian(sig)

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
    except Exception as e:
        print(f"[{day_str}] Erro no worker: {e}")
        return None

def main():
    if not API_KEY:
        raise ValueError("Variável DATABENTO_API_KEY não configurada.")

    end_dt = datetime.now(timezone.utc).date()
    start_dt = end_dt - timedelta(days=DAYS_BACK + 5)
    spy_hist = yf.download(
        "SPY", start=start_dt.strftime("%Y-%m-%d"), progress=False
    )
    if spy_hist.empty:
        print("Sem pregões encontrados no intervalo.")
        return

    spy_close = spy_hist["Close"].squeeze()
    valid_days = [d.strftime("%Y-%m-%d") for d in spy_close.index][-DAYS_BACK:]

    try:
        existing_df = pd.read_csv(CSV_PATH)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        existing_df = pd.DataFrame()

    processed_dates = (
        set(existing_df["date"].astype(str)) if not existing_df.empty else set()
    )
    tasks = [
        (d, float(spy_close.loc[d]))
        for d in valid_days
        if d not in processed_dates
    ]

    if not tasks:
        print("Todos os pregões já estão atualizados no CSV.")
        return

    # Processa múltiplos dias em paralelo (cada dia já usa 3 threads internas)
    workers = min(len(tasks), os.cpu_count() or 2)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = [r for r in pool.map(process_day_worker, tasks) if r is not None]

    if results:
        os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
        out_df = pd.concat(
            [existing_df, pd.DataFrame(results)], ignore_index=True
        )
        out_df = out_df.sort_values("date").drop_duplicates("date")
        out_df.to_csv(CSV_PATH, index=False)
        print(f"CSV atualizado com {len(results)} pregão(ões) em {CSV_PATH}.")

if __name__ == "__main__":
    main()