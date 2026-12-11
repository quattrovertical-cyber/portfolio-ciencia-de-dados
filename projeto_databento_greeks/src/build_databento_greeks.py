import os
from datetime import datetime, timedelta, timezone
import databento as db
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm
import yfinance as yf

API_KEY = os.environ.get("DATABENTO_API_KEY")
DAYS_BACK = int(os.environ.get("DAYS_BACK", "1"))
MAX_COST_USD = 2.00  # Trava de segurança por execução
CSV_PATH = os.path.join("data", "spy_greeks_history.csv")

client = db.Historical(API_KEY)
end_dt = datetime.now(timezone.utc).date()
start_dt = end_dt - timedelta(days=DAYS_BACK + 4)  # Margem para fins de semana/feriados

def fetch_opra_day(day_str: str):
    next_day = (pd.to_datetime(day_str) + timedelta(days=1)).strftime("%Y-%m-%d")
    schemas = ["definition", "ohlcv-1d", "statistics"]
    total_cost = sum(
        client.metadata.get_cost(
            dataset="OPRA.PILLAR", symbols=["SPY.OPT"], stype_in="parent",
            schema=s, start=day_str, end=next_day
        ) for s in schemas
    )
    print(f"[{day_str}] Custo estimado Databento: US$ {total_cost:.4f}")
    if total_cost > MAX_COST_USD:
        raise RuntimeError(f"Abortado: custo US$ {total_cost:.2f} excede trava de US$ {MAX_COST_USD:.2f}")

    dfs = {}
    for s in schemas:
        data = client.timeseries.get_range(
            dataset="OPRA.PILLAR", symbols=["SPY.OPT"], stype_in="parent",
            schema=s, start=day_str, end=next_day
        )
        dfs[s] = data.to_df().reset_index()
    return dfs["definition"], dfs["ohlcv-1d"], dfs["statistics"]

def bs_price(S, K, T, r, sigma, opt_type):
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    if opt_type == "C":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

def implied_vol(price, S, K, T, r, opt_type):
    intrinsic = max(0.0, S - K) if opt_type == "C" else max(0.0, K - S)
    if price <= intrinsic + 1e-4 or T <= 0:
        return np.nan
    try:
        return brentq(lambda x: bs_price(S, K, T, r, x, opt_type) - price, 1e-4, 5.0, maxiter=50)
    except Exception:
        return np.nan

def compute_exposures(df_def, df_ohlcv, df_stats, spot_price, trade_date):
    # Filtra Open Interest real (stat_type == 9 no OPRA)
    oi = df_stats[df_stats["stat_type"] == 9][["instrument_id", "quantity"]].rename(columns={"quantity": "oi"})
    px = df_ohlcv[["instrument_id", "close"]].rename(columns={"close": "opt_price"})
    meta = df_def[["instrument_id", "strike_price", "expiration", "instrument_class"]].drop_duplicates("instrument_id")

    df = meta.merge(oi, on="instrument_id").merge(px, on="instrument_id")
    df = df[(df["oi"] > 0) & (df["opt_price"] > 0)].copy()

    df["T"] = (pd.to_datetime(df["expiration"]).dt.tz_localize(None) - pd.to_datetime(trade_date)).dt.days / 365.0
    df = df[df["T"] > 0].copy()
    df["type"] = df["instrument_class"].map({"C": "C", "P": "P"})
    df = df.dropna(subset=["type"])

    r = 0.045  # Taxa livre de risco aproximada (US Treasury)
    df["iv"] = [
        implied_vol(p, spot_price, k, t, r, tp)
        for p, k, t, tp in zip(df["opt_price"], df["strike_price"], df["T"], df["type"])
    ]
    df = df.dropna(subset=["iv"])

    S, K, T, sig = spot_price, df["strike_price"].values, df["T"].values, df["iv"].values
    sqrtT = np.sqrt(T)
    d1 = (np.log(S / K) + (r + 0.5 * sig**2) * T) / (sig * sqrtT)
    d2 = d1 - sig * sqrtT
    pdf_d1 = norm.pdf(d1)
    is_call = (df["type"].values == "C")
    sign = np.where(is_call, 1.0, -1.0)
    oi_mult = df["oi"].values * 100.0

    delta = np.where(is_call, norm.cdf(d1), norm.cdf(d1) - 1.0)
    gamma = pdf_d1 / (S * sig * sqrtT)
    vega = S * pdf_d1 * sqrtT / 100.0
    vanna = -pdf_d1 * d2 / sig
    charm = -pdf_d1 * (2 * r * T - d2 * sig * sqrtT) / (2 * T * sig * sqrtT)

    # Exposições nocionais (Dealer positioning padrão: short put / long call ou convenção líquida)
    df["gex"] = gamma * oi_mult * (S**2) * 0.01 * sign
    df["dex"] = delta * oi_mult * S
    df["vex"] = vega * oi_mult * sign
    df["vanna_exp"] = vanna * oi_mult * S * sign
    df["charm_exp"] = charm * oi_mult * S

    # Walls e IV ATM
    calls = df[is_call].groupby("strike_price")["gex"].sum()
    puts = df[~is_call].groupby("strike_price")["gex"].abs().sum()
    call_wall = calls.idxmax() if not calls.empty else spot_price
    put_wall = puts.idxmax() if not puts.empty else spot_price

    # Gamma Flip (strike mais próximo onde o GEX acumulado cruza zero)
    gex_by_strike = df.groupby("strike_price")["gex"].sum().sort_index()
    cum_gex = gex_by_strike.cumsum()
    gamma_flip = cum_gex.abs().idxmin() if not cum_gex.empty else spot_price

    atm_df = df[(df["strike_price"] - spot_price).abs() <= 2.0]
    iv_atm = atm_df["iv"].mean() if not atm_df.empty else df["iv"].median()

    return {
        "date": trade_date,
        "spot": round(spot_price, 2),
        "net_gex_bi": round(df["gex"].sum() / 1e9, 4),
        "net_dex_bi": round(df["dex"].sum() / 1e9, 4),
        "net_vex_mi": round(df["vex"].sum() / 1e6, 4),
        "net_vanna_bi": round(df["vanna_exp"].sum() / 1e9, 4),
        "net_charm_bi": round(df["charm_exp"].sum() / 1e9, 4),
        "gamma_flip": round(gamma_flip, 2),
        "call_wall": round(call_wall, 2),
        "put_wall": round(put_wall, 2),
        "iv_atm": round(iv_atm * 100, 2),
    }

def main():
    if not API_KEY:
        raise ValueError("Variável DATABENTO_API_KEY não configurada.")

    spy_hist = yf.download("SPY", start=start_dt.strftime("%Y-%m-%d"), progress=False)
    if spy_hist.empty:
        print("Sem pregões encontrados no intervalo.")
        return

    # Normaliza índice de datas do yfinance
    spy_close = spy_hist["Close"].squeeze()
    valid_days = [d.strftime("%Y-%m-%d") for d in spy_close.index][-DAYS_BACK:]

    try:
        existing_df = pd.read_csv(CSV_PATH)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        existing_df = pd.DataFrame()

    processed_dates = set(existing_df["date"].astype(str)) if not existing_df.empty else set()

    new_rows = []
    for day_str in valid_days:
        if day_str in processed_dates:
            print(f"[{day_str}] Já processado no CSV. Pulando...")
            continue
        try:
            spot = float(spy_close.loc[day_str])
            df_def, df_ohlcv, df_stats = fetch_opra_day(day_str)
            if df_stats.empty or df_ohlcv.empty:
                print(f"[{day_str}] Dados OPRA ainda não consolidados.")
                continue
            row = compute_exposures(df_def, df_ohlcv, df_stats, spot, day_str)
            new_rows.append(row)
            print(f"[{day_str}] Sucesso -> GEX: {row['net_gex_bi']}B | Call Wall: {row['call_wall']} | Put Wall: {row['put_wall']}")
        except Exception as e:
            print(f"[{day_str}] Erro ao processar: {e}")

    if new_rows:
        os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
        out_df = pd.concat([existing_df, pd.DataFrame(new_rows)], ignore_index=True)
        out_df = out_df.sort_values("date").drop_duplicates("date")
        out_df.to_csv(CSV_PATH, index=False)
        print(f"CSV atualizado com {len(new_rows)} novo(s) dia(s) em {CSV_PATH}.")

if __name__ == "__main__":
    main()