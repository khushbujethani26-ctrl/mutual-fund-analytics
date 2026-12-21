"""Fetch NAV history from mfapi.in and save one raw CSV per scheme.

python live_nav_fetch.py               # verified codes (default)
python live_nav_fetch.py --task-codes  # codes exactly as written in the task sheet
"""
import argparse
from pathlib import Path

import pandas as pd
import requests

RAW = Path(__file__).parent / "data" / "raw" / "live_nav"
URL = "https://api.mfapi.in/mf/{}"

# label: (code in task sheet, verified code, words the returned name must contain)
SCHEMES = {
    "hdfc_top100": (125497, 119018, ("hdfc", "large cap")),
    "sbi_bluechip": (119551, 119598, ("sbi", "large cap")),
    "icici_bluechip": (120503, 120586, ("icici", "large cap")),
    "nippon_large_cap": (118632, 118632, ("nippon", "large cap")),
    "axis_bluechip": (119092, 120465, ("axis", "large cap")),
    "kotak_bluechip": (120841, 120152, ("kotak", "large cap")),
}


def fetch(code):
    response = requests.get(URL.format(code), timeout=30)
    response.raise_for_status()
    return response.json()


def to_frame(payload):
    meta, data = payload.get("meta") or {}, payload.get("data") or []
    if not data:
        raise ValueError("API returned no NAV rows")
    df = pd.DataFrame(data)  # raw values kept as received
    for key in ("scheme_code", "scheme_name", "fund_house", "scheme_category"):
        df[key] = meta.get(key)
    return df


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-codes", action="store_true")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    failed = []

    for label, (task_code, verified_code, words) in SCHEMES.items():
        code = task_code if args.task_codes else verified_code
        try:
            df = to_frame(fetch(code))
        except (requests.RequestException, ValueError) as error:
            print(f"FAILED {label} ({code}): {error}")
            failed.append(label)
            continue
        name = str(df["scheme_name"].iloc[0])
        if not all(word in name.lower() for word in words):
            print(f"WARNING {label}: code {code} is actually '{name}'")
        path = RAW / f"{label}_{code}.csv"
        df.to_csv(path, index=False)
        print(f"Saved {len(df):>5} rows  {name}  ->  {path.name}")

    if failed:
        raise SystemExit(f"Failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
