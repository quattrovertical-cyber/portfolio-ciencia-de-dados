import os
import time
import requests
import numpy as np
import pandas as pd
import yfinance as yf
from scipy.stats import norm

BASE_AV   = "https://alphavantage.co"
API_URL   = BASE_AV + "/query"
API_KEY   = os.environ.get("ALPHA_VANTAGE_KEY", "")
CSV_PATH  = "projeto_alphavantage_greeks/data/spy_greeks_history.csv"
SYMBOL    = "SPY"
RISK_FREE = 0.045
MAX_CALLS = 24

def fetch_av_options(date_str: str) -> pd.DataFrame:
    params = {
        "function": "HISTORICAL_OPTIONS",
        "symbol": SYMBOL,
        "date": date_str,
        "apikey": API_KEY
    }
    resp = requests.get(API_URL, params=params, timeout=30)
    resp.raise_for_status()
    payload = resp.json()

    if "Note" in payload or "Information" in payload:
        msg = payload.get("Note") or payload.get("Information")
        raise RuntimeError(f"Limite da API atingido: {msg}")

    rows = payload.get("data", [])
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)

def compute_day_metrics(df_day: pd.DataFrame, date_str: str, spot: float) -> dict:
    df = df_day.copy()
    num_cols = ["strike", "open_interest", "implied_volatility", "delta", "gamma", "vega"]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df = df[(df["strike"] > 0) & (df["open_interest"] > 0)]
    df = df[(df["implied_volatility"] > 0.01) & (df["implied_volatility"] < 3.0)]
    df = df[(df["strike"] >= spot * 0.85) & (df["strike"] <= spot * 1.15)]
    if df.empty:
        return None

    dt_curr = pd.to_datetime(date_str)
    dt_exp  = pd.to_datetime(df["expiration"])
    dte     = ((dt_exp - dt_curr).dt.days).clip(lower=1)
    T       = dte / 365.0
    sqrt_T  = np.sqrt(T)

    oi   = df["open_interest"]
    iv   = df["implied_volatility"]
    sign = np.where(df["type"].str.lower() == "call", 1.0, -1.0)

    d1     = (np.log(spot / df["strike"]) + (RISK_FREE + 0.5 * iv**2) * T) / (iv * sqrt_T)
    d2     = d1 - iv * sqrt_T
    pdf_d1 = norm.pdf(d1)

    vanna = -pdf_d1 * (d2 / iv)
    charm = -pdf_d1 * ((2.0 * RISK_FREE * T - d2 * iv * sqrt_T) / (2.0 * T * iv * sqrt_T))

    df["gex"]   = df["gamma"] * oi * 100.0 * (spot**2) * 0.01 * sign
    df["dex"]   = df["delta"] * oi * 100.0 * spot
    df["vex"]   = df["vega"]  * oi * 100.0 * sign
    df["vanna"] = vanna       * oi * 100.0 * spot * 0.01
    df["charm"] = charm       * oi * 100.0 * spot

    by_stk = df.groupby("strike", as_index=False)["gex"].sum().sort_values("strike")
    call_wall = float(by_stk.sort_values("gex", ascending=False).iloc[0]["strike"])
    put_wall  = float(by_stk.sort_values("gex", ascending=True).iloc[0]["strike"])

    by_stk["cum"] = by_stk["gex"].cumsum()
    flip = spot
    for i in range(1, len(by_stk)):
        c0, c1 = by_stk.iloc[i - 1]["cum"], by_stk.iloc[i]["cum"]
        if (c0 < 0 <= c1) or (c0 > 0 >= c1):
            flip = float(by_stk.iloc[i]["strike"])
            break

    atm = df[(df["strike"] >= spot * 0.985) & (df["strike"] <= spot * 1.015)]
    atm_iv = float(atm["implied_volatility"].mean() * 100.0) if not atm.empty else float(iv.median() * 100.0)

    return {
        "date": date_str,
        "spot": round(spot, 2),
        "gamma_flip": round(flip, 2),
        "call_wall": round(call_wall, 2),
        "put_wall": round(put_wall, 2),
        "net_gex_bi": round(df["gex"].sum() / 1e9, 4),
        "net_dex_bi": round(df["dex"].sum() / 1e9, 4),
        "net_vex_mi": round(df["vex"].sum() / 1e6, 2),
        "net_vanna_bi": round(df["vanna"].sum() / 1e9, 4),
        "net_charm_mi": round(df["charm"].sum() / 1e6, 2),
        "atm_iv": round(atm_iv, 2)
    }

def main():
    if not API_KEY:
        raise RuntimeError("Variável ALPHA_VANTAGE_KEY não configurada nos Secrets.")

    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    if os.path.exists(CSV_PATH):
        existing = pd.read_csv(CSV_PATH)
        saved_dates = set(existing["date"].astype(str).tolist())
    else:
        existing = pd.DataFrame()
        saved_dates = set()

    hist = yf.download(SYMBOL, start="2019-02-01", progress=False, auto_adjust=False)
    close_s = hist["Close"][SYMBOL] if isinstance(hist.columns, pd.MultiIndex) else hist["Close"]

    spot_map = {
        idx.strftime("%Y-%m-%d"): float(val)
        for idx, val in close_s.items()
        if pd.notna(val) and float(val) > 0
    }

    # Ordena do pregão mais recente para o mais antigo (garante hoje + backfill reverso)
    missing_dates = sorted([d for d in spot_map.keys() if d not in saved_dates], reverse=True)
    batch = missing_dates[:MAX_CALLS]
    if not batch:
        print("Histórico 100% atualizado.")
        return

    new_records = []
    for d_str in batch:
        print(f"Consultando {SYMBOL} em {d_str}...")
        try:
            df_day = fetch_av_options(d_str)
            if not df_day.empty:
                rec = compute_day_metrics(df_day, d_str, spot_map[d_str])
                if rec:
                    new_records.append(rec)
        except Exception as e:
            print(f"Parada segura em {d_str}: {e}")
            break
        time.sleep(1.3)

    if new_records:
        df_new   = pd.DataFrame(new_records)
        final_df = pd.concat([existing, df_new], ignore_index=True).drop_duplicates(subset=["date"]).sort_values("date")
        final_df.to_csv(CSV_PATH, index=False)
        print(f"Salvos {len(df_new)} pregões reais. Total acumulado: {len(final_df)}.")

if __name__ == "__main__":
    main()
