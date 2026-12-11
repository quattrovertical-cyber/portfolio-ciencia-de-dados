import os
import time
import requests
import numpy as np
import pandas as pd
from scipy.stats import norm

BASE_DOLT   = "https://dolthub.com"
API_OPTIONS = BASE_DOLT + "/api/v1alpha1/post-no-preference/options/master"
API_STOCKS  = BASE_DOLT + "/api/v1alpha1/post-no-preference/stocks/master"
CSV_PATH    = "projeto_dolthub_greeks/data/spy_greeks_history.csv"
SYMBOL      = "SPY"
RISK_FREE   = 0.045

def query_dolt(api_url: str, sql: str) -> pd.DataFrame:
    for tentativa in range(3):
        try:
            resp = requests.get(api_url, params={"q": sql}, timeout=90)
            resp.raise_for_status()
            data = resp.json()
            if data.get("query_execution_status") != "Success":
                raise RuntimeError(f"Erro SQL DoltHub: {data.get('query_execution_message')}")
            return pd.DataFrame(data.get("rows", []))
        except Exception as e:
            if tentativa == 2:
                raise
            print(f"Aviso na consulta ({e}), tentando novamente ({tentativa + 1}/3)...")
            time.sleep(3)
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

def main():
    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    if os.path.exists(CSV_PATH):
        existing = pd.read_csv(CSV_PATH)
        last_date = str(existing["date"].max()) if not existing.empty else "2019-02-01"
    else:
        existing = pd.DataFrame()
        last_date = "2019-02-01"

    print(f"Buscando pregões de {SYMBOL} na tabela leve stocks após {last_date}...")
    df_spot = query_dolt(
        API_STOCKS,
        f"SELECT date, close FROM ohlcv WHERE act_symbol = '{SYMBOL}' AND date > '{last_date}' ORDER BY date ASC"
    )
    if df_spot.empty:
        print("Nenhuma data nova encontrada.")
        return

    df_spot["close"] = pd.to_numeric(df_spot["close"], errors="coerce")
    df_spot = df_spot.dropna(subset=["close"])
    dates_list = df_spot["date"].tolist()
    spot_map   = dict(zip(df_spot["date"], df_spot["close"]))

    print(f"Total de {len(dates_list)} pregões para processar.")
    batch_size = 5

    for i in range(0, len(dates_list), batch_size):
        batch = dates_list[i : i + batch_size]
        d_start, d_end = batch[0], batch[-1]
        print(f"Lote {d_start} -> {d_end} ({i + len(batch)}/{len(dates_list)})")

        sql = (
            f"SELECT date, expiration, strike, call_put, vol, delta, gamma, theta, vega "
            f"FROM option_chain WHERE act_symbol = '{SYMBOL}' AND date >= '{d_start}' AND date <= '{d_end}'"
        )
        df_batch = query_dolt(API_OPTIONS, sql)
        if df_batch.empty:
            continue

        batch_records = []
        for d_str, group in df_batch.groupby("date"):
            spot = float(spot_map.get(d_str, 0.0))
            if spot > 0:
                rec = compute_day_metrics(group, spot)
                if rec:
                    batch_records.append(rec)

        if batch_records:
            df_new   = pd.DataFrame(batch_records)
            existing = pd.concat([existing, df_new], ignore_index=True).drop_duplicates(subset=["date"]).sort_values("date")
            existing.to_csv(CSV_PATH, index=False)

        time.sleep(0.2)

    print(f"Concluído com sucesso! Total histórico salvo: {len(existing)} pregões.")

if __name__ == "__main__":
    main()
