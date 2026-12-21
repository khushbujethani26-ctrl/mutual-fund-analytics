# Mutual Fund Analytics

## Setup
    python -m venv .venv
    .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt

## Day 1: data ingestion
1. Copy the 10 provided CSVs into `data/raw/`.
2. `python data_ingestion.py` (writes `reports/data_quality_summary.md`)
3. `python live_nav_fetch.py` (writes to `data/raw/live_nav/`)

## AMFI scheme codes
An AMFI code is a numeric ID for one specific scheme *plan and option*. Direct/Regular and
Growth/IDCW each have their own code. The number does not encode the fund house or category,
so always check the scheme name returned for a code.

Codes in the task sheet, checked against mfapi.in on 17 Dec 2026:

| Task label | Task code | What that code really is | Code used |
|---|---|---|---|
| HDFC Top 100 Direct | 125497 | SBI Small Cap, Direct Growth | 119018 |
| SBI Bluechip | 119551 | Aditya Birla SL Banking & PSU Debt, IDCW | 119598 |
| ICICI Bluechip | 120503 | Axis ELSS Tax Saver, Direct Growth | 120586 |
| Nippon Large Cap | 118632 | Nippon India Large Cap (correct) | 118632 |
| Axis Bluechip | 119092 | HDFC Money Market, Direct Growth | 120465 |
| Kotak Bluechip | 120841 | Quant Mid Cap, Direct Growth | 120152 |

The replacement funds are listed under "Large Cap" names, the current names of the former Bluechip / Top 100 schemes.
