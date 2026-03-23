# EDGAR Financial Analyst

Pulls 10-K financial data directly from SEC EDGAR API for analysis.

## Setup

```bash
# Activate virtual environment
source venv/bin/activate

# Install dependencies (already done)
pip install requests pandas openpyxl rich
```

## Run

```bash
python edgar.py
```

This will pull data for all 5 companies and save to `edgar_analysis.xlsx`.

## Companies Tracked

| Ticker | Company |
|--------|---------|
| DOCN | DigitalOcean |
| JAMF | Jamf Holding |
| DOMO | Domo |
| BAND | Bandwidth Inc |
| BASE | Couchbase |

## Files

| File | Purpose |
|------|---------|
| `edgar.py` | Main script — pulls and saves data |
| `companies.py` | List of companies and their CIK numbers |
| `edgar_analysis.xlsx` | Output — generated after running the script |
