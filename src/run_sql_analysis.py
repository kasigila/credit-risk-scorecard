"""Runs the SQL portfolio queries against the German Credit data.

The model in scorecard.py gets most of the attention, but honestly a
lot of credit risk work starts with plain SQL questions like the ones
in sql/portfolio_queries.sql. This script proves those queries run:
it loads the data into SQLite, runs every query in the file, and saves
each result as a CSV in results/.

Run it with:  python src/run_sql_analysis.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

from scorecard import RESULTS, load_data

ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "sql" / "portfolio_queries.sql"

# friendly names for the output files, in the same order the queries
# appear in the .sql file
NAMES = [
    "sql_1_portfolio_overall",
    "sql_2_bad_rate_by_purpose",
    "sql_3_bad_rate_by_duration",
    "sql_4_bad_rate_by_amount",
    "sql_5_bad_rate_by_employment",
    "sql_6_high_risk_segment",
]


def split_queries(sql_text):
    # my .sql file uses comment lines starting with -- and separates
    # queries with semicolons, so splitting is simple: drop the comment
    # lines, split on ;, keep anything that actually says SELECT
    lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
    chunks = "\n".join(lines).split(";")
    return [c.strip() for c in chunks if "SELECT" in c.upper()]


def main():
    RESULTS.mkdir(exist_ok=True)
    df = load_data()

    conn = sqlite3.connect(":memory:")
    df.to_sql("loan_applicants", conn, index=False)

    queries = split_queries(SQL_FILE.read_text())
    print(f"Found {len(queries)} queries in {SQL_FILE.name}")
    for name, query in zip(NAMES, queries):
        result = pd.read_sql_query(query, conn)
        out = RESULTS / f"{name}.csv"
        result.to_csv(out, index=False)
        print(f"\n{name} -> {out.name}")
        print(result.to_string(index=False))
    conn.close()


if __name__ == "__main__":
    main()
