"""Credit risk scorecard on the Statlog German Credit data.

I wanted one project that looks like the work I actually did at NMB,
where I helped with credit risk reporting for SME loans. So this is a
small, honest version of that: take loan applicants, learn who tended
to default, and turn that into a score a lender could use.

Run it with:  python src/scorecard.py
Everything it produces lands in the results folder.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# the raw file from UCI has no header row, just codes, so I name the
# columns myself here in the order the UCI documentation lists them
COLUMNS = [
    "checking_status",
    "duration_months",
    "credit_history",
    "purpose",
    "credit_amount",
    "savings_status",
    "employment_since",
    "installment_rate_percent",
    "personal_status_sex",
    "other_debtors",
    "present_residence_since",
    "property",
    "age_years",
    "other_installment_plans",
    "housing",
    "existing_credits",
    "job",
    "num_dependents",
    "telephone",
    "foreign_worker",
    "credit_class",
]

NUMERIC = [
    "duration_months",
    "credit_amount",
    "installment_rate_percent",
    "present_residence_since",
    "age_years",
    "existing_credits",
    "num_dependents",
]
CATEGORICAL = [c for c in COLUMNS if c not in NUMERIC and c != "credit_class"]

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "german.data"
RESULTS = ROOT / "results"


def load_data(path=DATA_FILE):
    # the file is space separated and the last column is the answer:
    # 1 means the loan was good, 2 means it went bad. I flip that into
    # is_bad, because predicting the bad outcome is what a lender cares
    # about and it reads more clearly in the results.
    df = pd.read_csv(path, sep=r"\s+", header=None, names=COLUMNS)
    df["is_bad"] = (df["credit_class"] == 2).astype(int)
    return df.drop(columns=["credit_class"])


def build_model():
    # one-hot for the coded categories, scaling for the numbers.
    # I also put an imputer in even though this dataset has no missing
    # values, because real bank data always does and I want the same
    # pipeline to survive that.
    preprocess = ColumnTransformer(
        [
            ("num", Pipeline([("imputer", SimpleImputer(strategy="median")),
                              ("scaler", StandardScaler())]), NUMERIC),
            ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                              ("onehot", OneHotEncoder(handle_unknown="ignore"))]), CATEGORICAL),
        ]
    )
    model = Pipeline(
        [
            ("prep", preprocess),
            # plain logistic regression on purpose. It is the industry
            # standard for scorecards, every coefficient can be explained
            # to a credit officer, and fancier models would be hard to
            # justify on only 1,000 rows.
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced")),
        ]
    )
    return model


def cutoff_sweep(y_true, y_prob, cutoffs=(0.30, 0.40, 0.50, 0.60, 0.70)):
    # a cutoff is where the lender draws the line. Above it, the model
    # says too risky and the loan is declined. A low cutoff is strict:
    # fewer approvals, but fewer bad loans slip through. A high cutoff
    # approves more people and lets more bad ones in with them.
    rows = []
    for cut in cutoffs:
        predicted_bad = y_prob >= cut
        approved = ~predicted_bad
        approval_rate = approved.mean()
        bad_rate_approved = y_true[approved].mean() if approved.sum() else 0.0
        rows.append(
            {
                "cutoff": cut,
                "approval_rate": round(float(approval_rate), 4),
                "bad_rate_among_approved": round(float(bad_rate_approved), 4),
                "approved_count": int(approved.sum()),
            }
        )
    return pd.DataFrame(rows)


def scorecard_points(model, X):
    # turning coefficients into points is the old school scorecard
    # trick. A bad outcome has positive log odds in my setup, so I flip
    # the sign: positive points mean safer. I multiply by 20 just to get
    # numbers a person can read, there is nothing magic about 20, it is
    # a scaling choice and the ranking stays exactly the same.
    clf = model.named_steps["clf"]
    feature_names = model.named_steps["prep"].get_feature_names_out()
    coefs = clf.coef_[0]
    points = pd.DataFrame(
        {"feature": feature_names, "coefficient": np.round(coefs, 4)}
    )
    points["points"] = (-points["coefficient"] * 20).round(0).astype(int)
    return points.sort_values("points", ascending=False)


def main():
    RESULTS.mkdir(exist_ok=True)
    df = load_data()
    X = df.drop(columns=["is_bad"])
    y = df["is_bad"]

    # fixed seed so anyone running this gets my exact numbers
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.30, random_state=42, stratify=y
    )

    model = build_model()
    model.fit(X_train, y_train)

    y_prob = model.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.50).astype(int)

    auc = roc_auc_score(y_test, y_prob)
    acc = accuracy_score(y_test, y_pred)
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()

    sweep = cutoff_sweep(y_test, y_prob)
    sweep.to_csv(RESULTS / "cutoff_analysis.csv", index=False)

    points = scorecard_points(model, X_train)
    points.to_csv(RESULTS / "scorecard_points.csv", index=False)

    metrics = {
        "dataset_rows": int(len(df)),
        "overall_bad_rate": round(float(y.mean()), 4),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "test_bad_rate": round(float(y_test.mean()), 4),
        "roc_auc": round(float(auc), 4),
        "accuracy_at_0_5": round(float(acc), 4),
        "confusion_matrix_at_0_5": {
            "true_negative_good_approved": int(tn),
            "false_positive_good_declined": int(fp),
            "false_negative_bad_approved": int(fn),
            "true_positive_bad_declined": int(tp),
        },
        "cutoff_analysis": sweep.to_dict(orient="records"),
    }
    with open(RESULTS / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    # chart 1: the ROC curve, basically how well the model separates
    # good loans from bad ones across every possible cutoff
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    plt.figure(figsize=(6, 5))
    plt.plot(fpr, tpr, color="#990000", label=f"Scorecard (AUC = {auc:.2f})")
    plt.plot([0, 1], [0, 1], linestyle="--", color="grey", label="Guessing")
    plt.xlabel("Share of good loans wrongly declined")
    plt.ylabel("Share of bad loans caught")
    plt.title("ROC curve, German Credit test set")
    plt.legend()
    plt.tight_layout()
    plt.savefig(RESULTS / "roc_curve.png", dpi=150)
    plt.close()

    # chart 2: the business trade-off. This is the chart I would
    # actually put in front of a credit manager.
    plt.figure(figsize=(6, 5))
    plt.plot(sweep["cutoff"], sweep["approval_rate"] * 100, marker="o",
             color="#333333", label="Approval rate %")
    plt.plot(sweep["cutoff"], sweep["bad_rate_among_approved"] * 100, marker="o",
             color="#990000", label="Bad rate among approved %")
    plt.xlabel("Cutoff (decline if predicted risk is above this)")
    plt.ylabel("Percent")
    plt.title("Approval rate vs bad rate by cutoff")
    plt.legend()
    plt.tight_layout()
    plt.savefig(RESULTS / "cutoff_tradeoff.png", dpi=150)
    plt.close()

    print(f"Rows: {len(df)}  Train: {len(X_train)}  Test: {len(X_test)}")
    print(f"Test ROC AUC: {auc:.4f}  Accuracy at 0.5: {acc:.4f}")
    print(sweep.to_string(index=False))
    print("Saved metrics, cutoff table, points table and charts to results/")


if __name__ == "__main__":
    main()
