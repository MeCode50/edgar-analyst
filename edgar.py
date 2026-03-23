"""
EDGAR Financial Data Puller
Pulls 10-K filings and key financial metrics from SEC EDGAR API
"""

import requests
import pandas as pd
from companies import COMPANIES

HEADERS = {"User-Agent": "edgar-analyst contact@example.com"}  # SEC requires this


def get_financial_facts(cik: str) -> dict:
    """Get all financial facts (every number ever reported) for a company"""
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    response = requests.get(url, headers=HEADERS)
    response.raise_for_status()
    return response.json()


def extract_metric(facts: dict, label: str, metric: str | list) -> pd.Series:
    """
    Extract a specific financial metric from the facts data.
    Merges data across all fallback tags so older years aren't missed.
    Returns a Series indexed by fiscal year, values in $M.
    """
    tags = [metric] if isinstance(metric, str) else metric
    combined = {}
    for tag in tags:
        try:
            data = facts["facts"]["us-gaap"][tag]["units"]["USD"]
            df = pd.DataFrame(data)
            df = df[df["form"] == "10-K"].copy()
            df = df[["end", "val"]].drop_duplicates(subset=["end"])
            df["year"] = df["end"].str[:4]
            df = df.drop_duplicates(subset=["year"], keep="last")
            for _, row in df.iterrows():
                # Later tags only fill in missing years, don't overwrite
                if row["year"] not in combined:
                    combined[row["year"]] = row["val"]
        except KeyError:
            continue
    if not combined:
        return pd.Series(name=label, dtype=float)
    s = pd.Series(combined, name=label).sort_index().tail(5)
    s = s / 1_000_000  # Convert to $M
    return s


def analyze_company(ticker: str) -> dict:
    """Pull and summarize key metrics for one company"""
    info = COMPANIES[ticker]
    cik = info["cik"]
    print(f"\nFetching data for {info['name']} ({ticker})...")

    facts = get_financial_facts(cik)

    metrics = {
        "Revenue":      ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"],
        "Cost of Revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
        "Net Income":   "NetIncomeLoss",
        "Total Assets": "Assets",
        "Cash":         "CashAndCashEquivalentsAtCarryingValue",
        "Total Debt":   ["LongTermDebt", "LongTermDebtNoncurrent", "DebtAndCapitalLeaseObligations"],
    }

    results = {}
    for label, gaap_key in metrics.items():
        s = extract_metric(facts, label, gaap_key)
        if not s.empty:
            results[label] = s
            print(f"  ✓ {label}")
        else:
            print(f"  ✗ {label} (not found)")

    return results


def build_summary(all_data: dict) -> dict:
    """Build one clean DataFrame per company with metrics as rows, years as columns"""
    summaries = {}
    for ticker, metrics in all_data.items():
        if not metrics:
            continue
        df = pd.DataFrame(metrics).T  # rows = metrics, cols = years

        # Add Gross Margin % row
        if "Revenue" in metrics and "Cost of Revenue" in metrics:
            rev = df.loc["Revenue"]
            cogs = df.loc["Cost of Revenue"]
            gross_margin = ((rev - cogs) / rev * 100).round(1)
            gross_margin.name = "Gross Margin %"
            df = pd.concat([df, gross_margin.to_frame().T])

        # Add Revenue Growth % row
        if "Revenue" in metrics:
            rev = df.loc["Revenue"]
            growth = rev.pct_change() * 100
            growth.name = "Revenue Growth %"
            df = pd.concat([df, growth.to_frame().T])

        df.index.name = "Metric ($M unless noted)"
        summaries[ticker] = df
    return summaries


def save_to_excel(summaries: dict, filename: str = "edgar_analysis.xlsx"):
    if not summaries:
        print("\nNo data to save.")
        return
    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        for ticker, df in summaries.items():
            df.to_excel(writer, sheet_name=ticker, float_format="%.1f")
    print(f"\nSaved to {filename}")


def print_report(summaries: dict):
    """Print a clean terminal report"""
    for ticker, df in summaries.items():
        name = COMPANIES[ticker]["name"]
        print(f"\n{'='*60}")
        print(f"  {name} ({ticker})")
        print(f"{'='*60}")
        print(df.to_string(float_format=lambda x: f"{x:,.1f}"))
    print()


if __name__ == "__main__":
    all_data = {}

    for ticker in COMPANIES:
        try:
            all_data[ticker] = analyze_company(ticker)
        except Exception as e:
            print(f"  ERROR for {ticker}: {e}")

    summaries = build_summary(all_data)
    print_report(summaries)
    save_to_excel(summaries)
    print("Done! Open edgar_analysis.xlsx to see the data.")
