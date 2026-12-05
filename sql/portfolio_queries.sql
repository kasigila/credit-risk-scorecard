-- Credit risk portfolio queries
-- =============================
-- These are the questions I would ask first when handed a new loan
-- portfolio. Each one is written against a table called loan_applicants
-- with one row per applicant and these columns:
--
--   checking_status text, duration_months int, credit_history text,
--   purpose text, credit_amount int, savings_status text,
--   employment_since text, installment_rate_percent int,
--   personal_status_sex text, other_debtors text,
--   present_residence_since int, property text, age_years int,
--   other_installment_plans text, housing text, existing_credits int,
--   job text, num_dependents int, telephone text, foreign_worker text,
--   is_bad int  (1 = the loan defaulted / went bad, 0 = it was repaid)
--
-- The categorical columns hold the original UCI codes. The dictionary
-- for every code is in data/README.md. src/run_sql_analysis.py loads
-- the data into SQLite and runs everything in this file.

-- 1. How risky is this portfolio overall?
-- The starting point for any credit conversation: what share of loans
-- went bad, and how much money was in them.
SELECT
    COUNT(*) AS total_loans,
    SUM(is_bad) AS bad_loans,
    ROUND(100.0 * AVG(is_bad), 1) AS bad_rate_percent,
    SUM(credit_amount) AS total_credit_amount
FROM loan_applicants;

-- 2. Which loan purposes go bad most often?
-- Purpose codes decoded: A40 car (new), A41 car (used),
-- A42 furniture/equipment, A43 radio/television, A44 domestic appliances,
-- A45 repairs, A46 education, A48 retraining, A49 business,
-- A410 others.
-- If one purpose is much riskier than the rest, underwriting should
-- look harder at those applications.
SELECT
    CASE purpose
        WHEN 'A40' THEN 'car (new)'
        WHEN 'A41' THEN 'car (used)'
        WHEN 'A42' THEN 'furniture/equipment'
        WHEN 'A43' THEN 'radio/television'
        WHEN 'A44' THEN 'domestic appliances'
        WHEN 'A45' THEN 'repairs'
        WHEN 'A46' THEN 'education'
        WHEN 'A48' THEN 'retraining'
        WHEN 'A49' THEN 'business'
        WHEN 'A410' THEN 'others'
        ELSE purpose
    END AS purpose_label,
    COUNT(*) AS loans,
    ROUND(100.0 * AVG(is_bad), 1) AS bad_rate_percent
FROM loan_applicants
GROUP BY purpose
ORDER BY bad_rate_percent DESC;

-- 3. Do longer loans go bad more?
-- A loan that runs for four years has a lot more time for something to
-- go wrong in a borrower's life than a six month loan.
SELECT
    CASE
        WHEN duration_months <= 12 THEN 'up to 12 months'
        WHEN duration_months <= 24 THEN '13 to 24 months'
        WHEN duration_months <= 36 THEN '25 to 36 months'
        ELSE 'over 36 months'
    END AS duration_band,
    COUNT(*) AS loans,
    ROUND(100.0 * AVG(is_bad), 1) AS bad_rate_percent,
    ROUND(AVG(credit_amount)) AS avg_credit_amount
FROM loan_applicants
GROUP BY duration_band
ORDER BY MIN(duration_months);

-- 4. Do bigger loans go bad more?
-- Size matters for loss even when the bad rate is the same, so I check
-- whether large loans are also riskier in the first place.
SELECT
    CASE
        WHEN credit_amount < 2000 THEN 'under 2000'
        WHEN credit_amount < 5000 THEN '2000 to 4999'
        WHEN credit_amount < 10000 THEN '5000 to 9999'
        ELSE '10000 and over'
    END AS amount_band,
    COUNT(*) AS loans,
    ROUND(100.0 * AVG(is_bad), 1) AS bad_rate_percent
FROM loan_applicants
GROUP BY amount_band
ORDER BY MIN(credit_amount);

-- 5. Does employment length tell us anything?
-- Employment codes: A71 unemployed, A72 less than 1 year,
-- A73 1 to 4 years, A74 4 to 7 years, A75 7 or more years.
-- A steady job usually means steady income to repay with, and this
-- query checks whether the data backs that up.
SELECT
    CASE employment_since
        WHEN 'A71' THEN 'unemployed'
        WHEN 'A72' THEN 'less than 1 year'
        WHEN 'A73' THEN '1 to 4 years'
        WHEN 'A74' THEN '4 to 7 years'
        WHEN 'A75' THEN '7 or more years'
        ELSE employment_since
    END AS employment_label,
    COUNT(*) AS loans,
    ROUND(100.0 * AVG(is_bad), 1) AS bad_rate_percent
FROM loan_applicants
GROUP BY employment_since
ORDER BY employment_since;

-- 6. What does the highest risk segment look like?
-- This combines the patterns above into one segment a credit team
-- would watch closely: a checking account below zero (A11) or no
-- checking account at all (A14), a long term, and a large amount.
-- I want its size and its bad rate in one place.
SELECT
    COUNT(*) AS segment_loans,
    ROUND(100.0 * AVG(is_bad), 1) AS segment_bad_rate_percent,
    SUM(credit_amount) AS segment_credit_amount
FROM loan_applicants
WHERE checking_status IN ('A11', 'A14')
  AND duration_months > 24
  AND credit_amount >= 5000;
