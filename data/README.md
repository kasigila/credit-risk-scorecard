# About the data

## Source

This project uses the **Statlog (German Credit Data)** dataset from the
UCI Machine Learning Repository, donated by Professor Dr. Hans Hofmann
of the University of Hamburg.

- Dataset page: https://archive.ics.uci.edu/dataset/144/statlog+german+credit+data
- Download used here: https://archive.ics.uci.edu/static/public/144/statlog+german+credit+data.zip
- The file I use is `german.data`, the original version with coded
  categorical attributes.

The dataset is a long standing public benchmark for credit scoring
research. It is committed in this folder (1,000 rows, about 78 KB)
because UCI makes it freely available for research use and the project
needs to run without hunting for the file. Please cite UCI and the
original donor if you reuse it. If you ever need to fetch it again,
`python data/get_data.py` downloads the official zip and extracts
`german.data`.

## What is in it

One row per loan applicant: 1,000 applicants, 20 attributes, and a
final column with the outcome. The outcome is coded 1 for a good loan
(repaid) and 2 for a bad loan (defaulted). In the code I turn that into
`is_bad`, where 1 means bad. Overall, 700 loans were good and 300 went
bad, so the portfolio bad rate is 30.0%.

Amounts are in Deutsche Marks, which tells you how old this data is.
Treat the patterns as the lesson, not the exact numbers.

## Column dictionary

The columns in the order they appear in `german.data`, with the names
used in the code and in the SQL table `loan_applicants`.

| # | Column name | Type | Meaning and codes |
|---|---|---|---|
| 1 | checking_status | categorical | Status of existing checking account. A11: below 0 DM. A12: 0 to under 200 DM. A13: 200 DM or more, or salary assigned for at least 1 year. A14: no checking account |
| 2 | duration_months | numeric | Loan duration in months |
| 3 | credit_history | categorical | A30: no credits taken, or all credits paid back properly. A31: all credits at this bank paid back properly. A32: existing credits paid back properly so far. A33: delay in paying off in the past. A34: critical account, other credits exist elsewhere |
| 4 | purpose | categorical | A40: car (new). A41: car (used). A42: furniture/equipment. A43: radio/television. A44: domestic appliances. A45: repairs. A46: education. A48: retraining. A49: business. A410: others |
| 5 | credit_amount | numeric | Loan amount in DM |
| 6 | savings_status | categorical | Savings account or bonds. A61: under 100 DM. A62: 100 to under 500 DM. A63: 500 to under 1,000 DM. A64: 1,000 DM or more. A65: unknown or no savings account |
| 7 | employment_since | categorical | Present employment since. A71: unemployed. A72: under 1 year. A73: 1 to under 4 years. A74: 4 to under 7 years. A75: 7 years or more |
| 8 | installment_rate_percent | numeric | Installment rate as a percentage of disposable income |
| 9 | personal_status_sex | categorical | A91: male, divorced/separated. A92: female, divorced/separated/married. A93: male, single. A94: male, married/widowed. A95: female, single |
| 10 | other_debtors | categorical | Other debtors or guarantors. A101: none. A102: co-applicant. A103: guarantor |
| 11 | present_residence_since | numeric | Years at present residence |
| 12 | property | categorical | A121: real estate. A122: building society savings agreement or life insurance. A123: car or other property. A124: unknown or no property |
| 13 | age_years | numeric | Age in years |
| 14 | other_installment_plans | categorical | A141: bank. A142: stores. A143: none |
| 15 | housing | categorical | A151: rent. A152: own. A153: for free |
| 16 | existing_credits | numeric | Number of existing credits at this bank |
| 17 | job | categorical | A171: unemployed or unskilled, non-resident. A172: unskilled, resident. A173: skilled employee or official. A174: management, self-employed, or highly qualified |
| 18 | num_dependents | numeric | Number of people the applicant provides maintenance for |
| 19 | telephone | categorical | A191: none. A192: yes, registered under the customer's name |
| 20 | foreign_worker | categorical | A201: yes. A202: no |
| 21 | credit_class (target) | numeric | 1 = good loan, 2 = bad loan. Recoded in the code as `is_bad` |

## One thing worth knowing

UCI documents a cost matrix for this dataset: calling a bad customer
good costs 5, while calling a good customer bad costs 1. In plain
terms, approving someone who defaults hurts a lender about five times
more than turning away someone who would have repaid. That idea sits
behind the cutoff analysis in this project.
