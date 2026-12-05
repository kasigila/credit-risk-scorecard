# Credit Risk Scorecard

A small, complete credit scoring project: SQL portfolio analysis, a logistic regression scorecard, and the cutoff decision a lender has to make after the model is built.

## The problem

Every loan application is a bet. Approve someone who defaults and the lender loses money. Decline someone who would have repaid and the lender loses a good customer, which also costs money, just less. Credit risk work is about pricing that bet with data instead of gut feeling.

I built this after my internship at NMB Bank Plc in Tanzania, where I worked on credit risk pipelines and loan default models for SME lending. This project is that same kind of work, rebuilt on public data so anyone can run it and check every number.

## The data

The Statlog German Credit dataset, from the UCI Machine Learning Repository (donated by Professor Hans Hofmann, University of Hamburg).

- 1,000 loan applicants, 20 attributes each, plus the outcome
- 700 loans were repaid (good) and 300 defaulted (bad), a portfolio bad rate of 30.0%
- Full source, license notes, and a column by column dictionary are in [data/README.md](data/README.md)

## Approach

1. **Ask the portfolio questions first, in SQL.** Six documented queries in [sql/portfolio_queries.sql](sql/portfolio_queries.sql) cover the overall bad rate, bad rate by purpose, by duration, by loan size, by employment length, and one combined high risk segment. [src/run_sql_analysis.py](src/run_sql_analysis.py) loads the data into SQLite, runs the queries, and saves the answers as CSVs.
2. **Build the scorecard.** [src/scorecard.py](src/scorecard.py) splits the data into 700 training rows and 300 test rows (stratified, fixed seed 42), one-hot encodes the categorical codes, scales the numeric columns, and fits a logistic regression with balanced class weights.
3. **Turn coefficients into points.** The model output also gets converted into a simple scorecard points table ([results/scorecard_points.csv](results/scorecard_points.csv)), the way traditional scorecards are presented to credit officers.
4. **Make the cutoff decision explicit.** A model gives probabilities. A lender still has to choose where to draw the line, so the project prices that choice at five cutoffs.

## What the SQL found

A few patterns stood out before any modelling:

| Question | Finding |
|---|---|
| Overall bad rate | 30.0% of 1,000 loans, on 3,271,258 DM of lending |
| Loan duration | Loans over 36 months went bad 51.7% of the time. Loans up to 12 months went bad 21.2% of the time |
| Loan size | Loans of 10,000 DM and over went bad 60.0% of the time (40 loans). Loans under 2,000 DM went bad 28.0% of the time |
| Purpose | Education loans had the highest bad rate at 44.0% (50 loans). Used car loans were lowest among the larger groups at 16.5% |
| Employment | Applicants employed under 1 year went bad 40.7% of the time. Those employed 4 to 7 years went bad 22.4% of the time |
| High risk segment | 79 loans combined a checking account below zero or no checking account, a term over 24 months, and an amount of 5,000 DM or more. Their bad rate was 40.5%, and they held 656,162 DM of the lending |

Duration is the clearest single signal in the portfolio. The longer the loan runs, the more life can happen to the borrower.

## Model results

On the 300 test applicants the model never trained on:

- **ROC AUC: 0.804**
- **Accuracy at a 0.50 cutoff: 0.730**
- Confusion matrix at 0.50: 150 good applicants approved, 69 bad applicants correctly declined, 60 good applicants declined, and 21 bad applicants approved

That last number is the expensive one. UCI's documentation for this dataset puts the cost of approving a defaulter at about five times the cost of declining a good applicant, which is why the cutoff analysis matters more than headline accuracy.

![ROC curve](results/roc_curve.png)

## The cutoff decision

| Cutoff | Approval rate | Bad rate among approved | Approved (of 300) |
|---|---|---|---|
| 0.30 | 39.3% | 8.5% | 118 |
| 0.40 | 49.3% | 9.5% | 148 |
| 0.50 | 57.0% | 12.3% | 171 |
| 0.60 | 66.0% | 16.2% | 198 |
| 0.70 | 76.0% | 18.9% | 228 |

![Approval rate vs bad rate by cutoff](results/cutoff_tradeoff.png)

Read it as a menu. A strict lender at 0.30 approves about 4 in 10 applicants and keeps the bad rate in the book at 8.5%. A growth focused lender at 0.70 approves about 3 in 4 and accepts a bad rate more than twice as high. Neither is automatically right. It depends on the lender's loss appetite, and now the price of each option is a number instead of an opinion.

In the points table, the single riskiest factor was an education loan purpose (minus 21 points). A checking account below zero cost 12 points, and savings under 100 DM cost 13 points. Steady employment for 4 to 7 years added 14 points. The full table is in [results/scorecard_points.csv](results/scorecard_points.csv).

## Limitations

- **The data is old.** These are German loans in Deutsche Marks. The method transfers to a modern portfolio, the exact numbers do not. A real scorecard would be retrained on current, local data.
- **The sample is small.** 1,000 rows is a teaching dataset. Production scorecards train on far larger portfolios, and estimates from a sample this size move around.
- **Fairness needs real work.** Two attributes in this dataset, personal status and sex, and foreign worker status, are protected characteristics. A lender today could not score applicants on them. A production version should drop them and test the remaining model for fairness across groups.
- **This is not a production system.** It is a learning project that follows production shaped steps: documented data, reproducible splits, an honest test set, and saved outputs.

## How to run

```bash
pip install -r requirements.txt
python src/scorecard.py          # trains the model, writes results/metrics.json, charts and CSVs
python src/run_sql_analysis.py   # runs the SQL queries, writes results/sql_*.csv
pytest                           # runs the tests
```

The notebook in [notebooks/analysis.ipynb](notebooks/analysis.ipynb) walks through the same work step by step with the reasoning in plain language. If `data/german.data` is ever missing, `python data/get_data.py` downloads it again from UCI.

## Repository structure

```
credit-risk-scorecard/
├── README.md
├── data/
│   ├── README.md            # source, attribution, column dictionary
│   ├── german.data          # the public dataset, 1,000 rows
│   └── get_data.py          # re-downloads the data from UCI
├── notebooks/
│   └── analysis.ipynb       # the story version, executed with outputs
├── results/
│   ├── metrics.json         # headline model metrics
│   ├── cutoff_analysis.csv  # approval rate vs bad rate by cutoff
│   ├── scorecard_points.csv # points per factor
│   ├── roc_curve.png
│   ├── cutoff_tradeoff.png
│   └── sql_*.csv            # output of each SQL query
├── sql/
│   └── portfolio_queries.sql
├── src/
│   ├── scorecard.py         # the model pipeline
│   └── run_sql_analysis.py  # loads SQLite and runs the SQL file
└── tests/
    └── test_scorecard.py
```

## Possible next steps

- Rebuild the model without the protected attributes and compare its AUC to the full model, so the fairness cost is measured instead of guessed.
- Add a proper cost based cutoff, using the 5 to 1 cost ratio from the UCI documentation to pick the cutoff that minimises expected loss.
- Try a gradient boosting model as a challenger and see how much AUC the extra complexity actually buys on this sample size.

## Author

Karen Marie Kasigila. Master of Data Analytics candidate at Western University (Finance, Banking and Insurance stream), BSc Data Science, Andrews University. Background in credit risk and data science internships in banking and health research.

Dataset credit: Statlog (German Credit Data), UCI Machine Learning Repository, donated by Professor Dr. Hans Hofmann. https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data
