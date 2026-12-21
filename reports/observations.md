# Data observations (Day 1)

## Checks passed
- All 10 files load. No duplicate rows.
- All 40 fund_master AMFI codes exist in nav_history (1,150 NAV rows each, 3 Jan 2022 to 29 May 2026).
- No zero or negative NAVs, and no one-day NAV move above 10%.
- Portfolio weights add up to about 100% for each of the 34 funds with holdings.

## Things to note
1. SIP file: yoy_growth_pct is blank for the 12 months of 2022 (no earlier year in the file).
2. Portfolio holdings: the same stock has very different prices on the same date across funds.
3. SIP file: new SIP accounts show 46.0 lakh in April 2025, while nearby months are about 8 to 10.
4. SIP file: SIP AUM jumps from 9.7 to 13.0 lakh crore between December 2024 and January 2025.
5. NAV history has a value for every weekday, including market holidays.
6. AUM and folio files use uneven date intervals.
7. Time periods differ: transactions end May 2025, category inflows cover April 2024 to March 2025, NAV runs to May 2026.
8. Scheme codes in these files do not match the same funds on mfapi.in (see README). Do not join live NAV to these files by code.
