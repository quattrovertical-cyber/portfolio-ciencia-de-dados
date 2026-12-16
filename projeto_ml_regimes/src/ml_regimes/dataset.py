"""Build deterministic fold-cutoff targets from normalized market data."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
import json
import tomllib
from typing import Any

from ml_regimes.ingestion import InputContractError, ingest_mt5_csv
from ml_regimes.bootstrap import LOCAL_ARTIFACT_ROOT


class DatasetError(ValueError):
    """Raised when a declared fold cannot produce valid future targets."""


def build_fold_dataset(config_path: Path) -> dict[str, Any]:
    """Produce horizon targets at one WFA fold cutoff without future leakage."""
    path=config_path.resolve()
    try:
        data=tomllib.loads(path.read_text(encoding="utf-8")); run=data["run"]; fold=data["fold"]
        source=(path.parent/run["input_path"]).resolve(); origin=run["origin"]; cutoff=fold["cutoff"]
    except (OSError, KeyError, tomllib.TOMLDecodeError) as error:
        raise DatasetError("configuration requires [run] input_path/origin and [fold] cutoff") from error
    record=ingest_mt5_csv(source, origin); bars=record["market_data"]["bars"]
    by_time={bar["timestamp"]:bar for bar in bars}; start=datetime.fromisoformat(cutoff)
    if start.tzinfo is None or start.isoformat() not in by_time:
        raise DatasetError("cutoff must be an existing UTC bar timestamp")
    base=by_time[start.isoformat()]["close"]
    horizons={"15m":timedelta(minutes=15),"30m":timedelta(minutes=30),"1h":timedelta(hours=1),"4h":timedelta(hours=4)}
    targets={}; rejected=[]
    for name, delta in horizons.items():
        end=(start+delta).isoformat()
        if end not in by_time:
            rejected.append({"horizon":name,"reason":"insufficient_support_or_gap"}); continue
        segment=[bar for bar in bars if start.isoformat() < bar["timestamp"] <= end]
        if len(segment) != int(delta.total_seconds()/60):
            rejected.append({"horizon":name,"reason":"gap"}); continue
        closes=[bar["close"] for bar in segment]; displacement=closes[-1]-base
        targets[name]={"direction":(displacement>0)-(displacement<0),"signed_displacement":displacement,"amplitude":max(closes)-min(closes),"upper_excursion":max(closes)-base,"lower_excursion":min(closes)-base,"directional_efficiency":abs(displacement)/sum(abs(b-a) for a,b in zip([base]+closes,closes)) if any(a!=b for a,b in zip([base]+closes,closes)) else 0.0}
    dates=[]
    for bar in bars:
        date=datetime.fromisoformat(bar["timestamp"]).date()
        if date > start.date() and date not in dates:
            dates.append(date)
    for name, position in (("D1", 0), ("W1", 4)):
        if len(dates) <= position:
            rejected.append({"horizon":name,"reason":"insufficient_trading_dates"}); continue
        selected=[bar for bar in bars if datetime.fromisoformat(bar["timestamp"]).date()==dates[position]]
        close=selected[-1]["close"]; displacement=close-base
        targets[name]={"direction":(displacement>0)-(displacement<0),"signed_displacement":displacement,"amplitude":max(bar["close"] for bar in selected)-min(bar["close"] for bar in selected),"upper_excursion":max(bar["close"] for bar in selected)-base,"lower_excursion":min(bar["close"] for bar in selected)-base,"directional_efficiency":1.0}
    artifact=LOCAL_ARTIFACT_ROOT/"datasets"/f"{record['input_identity']['sha256']}-{start.strftime('%Y%m%dT%H%M%SZ')}.json"
    result={"status":"built","fold_cutoff":start.isoformat(),"input_identity":record["input_identity"],"targets":targets,"rejections":rejected,"artifact":{"record_path":str(artifact)}}
    artifact.parent.mkdir(parents=True,exist_ok=True)
    artifact.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return result
