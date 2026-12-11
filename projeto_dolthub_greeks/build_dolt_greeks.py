import os
import time
import requests
import numpy as np
import pandas as pd
import yfinance as yf
from scipy.stats import norm
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DOLT   = "https://www.dolthub.com"
API_OPTIONS = BASE_DOLT + "/api/v1alpha1/post-no-preference/options/master"
CSV_PATH    = "projeto_dolthub_greeks/data/spy_greeks_history.csv"
SYMBOL      = "SPY"
RISK_FREE   = 0.045

def fetch_day_options(date_str: str) -> pd.DataFrame:
    sql = (
        f"SELECT expiration, strike, call_put, vol, delta, gamma, theta, vega "
        f"FROM option_chain WHERE date = '{date_str}' AND act_symbol = '{SYMBOL}'"
    )
    for tentativa in range(3):
        try:
            resp = requests.get(API_OPTIONS, params={"q": sql}, timeout=25)
            resp.raise_for_status()
            data = resp.json()
            if data.get("query_execution_status") == "Success":
                rows = data.get("rows", [])
                if not rows:
                    return pd.DataFrame()
                df = pd.DataFrame(rows)
                df["date"] = date_str
                return df
        except Exception:
            time.sleep(1.5 * (tentativa + 1))
    return pd.DataFrame()

def compute_day_metrics(df_day: pd.DataFrame, spot: float) -> dict:
    df = df_day.copy()
    for col in ["strike", "vol", "delta", "gamma", "vega", "theta"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df = df[(df["strike"] > 0) & (df["vol"] > 0.01) & (df["vol"] < 3.0)]
    df = df[(df["strike"] >= spot * 0.85) & (df["strike"] <= spot * 1.15)]
    if df.empty:
        return None

    dt_curr = pd.to_datetime(df["date"].iloc[0])
    dt_exp  = pd.to_datetime(df["expiration"])
    dte     = ((dt_exp - dt_curr).dt.days).clip(lower=1)
    T       = dte / 365.0
    sqrt_T  = np.sqrt(T)

    moneyness = np.abs(np.log(spot / df["strike"]))
    weight    = np.exp(-12.0 * moneyness) * (1.0 / np.sqrt(dte)) * 1000.0
    sign      = np.where(df["call_put"].str.upper().str.startswith("C"), 1.0, -1.0)

    d1     = (np.log(spot / df["strike"]) + (RISK_FREE + 0.5 * df["vol"]**2) * T) / (df["vol"] * sqrt_T)
    d2     = d1 - df["vol"] * sqrt_T
    pdf_d1 = norm.pdf(d1)

    vanna = -pdf_d1 * (d2 / df["vol"])
    charm = -pdf_d1 * ((2.0 * RISK_FREE * T - d2 * df["vol"] * sqrt_T) / (2.0 * T * df["vol"] * sqrt_T))

    df["gex"]   = df["gamma"] * weight * 100.0 * (spot**2) * 0.01 * sign
    df["dex"]   = df["delta"] * weight * 100.0 * spot
    df["vex"]   = df["vega"]  * weight * 100.0 * sign
    df["vanna"] = vanna       * weight * 100.0 * spot * 0.01
    df["charm"] = charm       * weight * 100.0 * spot

    by_stk = df.groupby("strike", as_index=False)["gex"].sum().sort_values("strike")
    by_stk["cum"] = by_stk["gex"].cumsum()
    flip = spot
    for i in range(1, len(by_stk)):
        c0, c1 = by_stk.iloc[i - 1]["cum"], by_stk.iloc[i]["cum"]
        if (c0 < 0 <= c1) or (c0 > 0 >= c1):
            flip = float(by_stk.iloc[i]["strike"])
            break

    atm = df[(df["strike"] >= spot * 0.985) & (df["strike"] <= spot * 1.015)]
    atm_iv = float(atm["vol"].mean() * 100.0) if not atm.empty else float(df["vol"].median() * 100.0)

    return {
        "date": df["date"].iloc[0],
        "spot": round(spot, 2),
        "gamma_flip": round(flip, 2),
        "net_gex": round(df["gex"].sum() / 1e7, 4),
        "net_dex": round(df["dex"].sum() / 1e7, 4),
        "net_vex": round(df["vex"].sum() / 1e5, 4),
        "net_vanna": round(df["vanna"].sum() / 1e6, 4),
        "net_charm": round(df["charm"].sum() / 1e5, 4),
        "atm_iv": round(atm_iv, 2)
    }

def process_single_day(date_str: str, spot: float):
    df_day = fetch_day_options(date_str)
    if df_day.empty:
        return None
    return compute_day_metrics(df_day, spot)

def main():
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    if os.path.exists(CSV_PATH):
        existing = pd.read_csv(CSV_PATH)
        last_date = str(existing["date"].max()) if not existing.empty else "2019-02-01"
    else:
        existing = pd.DataFrame()
        last_date = "2019-02-01"

    print(f"Baixando calendário e preços de {SYMBOL} via Yahoo Finance após {last_date}...")
    hist = yf.download(SYMBOL, start=last_date, progress=False, auto_adjust=False)
    if hist.empty:
        print("Nenhum dado retornado pelo Yahoo Finance.")
        return

    if isinstance(hist.columns, pd.MultiIndex):
        close_series = hist["Close"][SYMBOL]
    else:
        close_series = hist["Close"]

    spot_map = {}
    for idx, val in close_series.items():
        d_str = idx.strftime("%Y-%m-%d")
        if d_str > last_date and pd.notna(val) and float(val) > 0:
            spot_map[d_str] = float(val)

    dates_list = sorted(spot_map.keys())
    if not dates_list:
        print("Nenhuma data nova para processar.")
        return

    print(f"Total de {len(dates_list)} pregões para consultar no DoltHub (via chave primária)...")
    chunk_size = 40

    for i in range(0, len(dates_list), chunk_size):
        chunk = dates_list[i : i + chunk_size]
        print(f"Bloco {chunk[0]} -> {chunk[-1]} ({i + len(chunk)}/{len(dates_list)})")
        records = []

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(process_single_day, d, spot_map[d]): d for d in chunk}
            for fut in as_completed(futures):
                rec = fut.result()
                if rec:
                    records.append(rec)

        if records:
            df_new   = pd.DataFrame(records)
            existing = pd.concat([existing, df_new], ignore_index=True).drop_duplicates(subset=["date"]).sort_values("date")
            existing.to_csv(CSV_PATH, index=False)

    print(f"Finalizado! Total de pregões salvos no CSV: {len(existing)}")

if __name__ == "__main__":
    main()
