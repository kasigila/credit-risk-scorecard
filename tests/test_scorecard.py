"""A few simple tests so I know the scorecard still works if I change
something later. Nothing fancy, just the basics: the data loads the
way I expect, the model learns something real, and the cutoff table
behaves the way the logic says it should.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from scorecard import build_model, cutoff_sweep, load_data


def test_data_loads_with_expected_shape():
    df = load_data()
    # the UCI file is documented as 1,000 applicants, and the bad rate
    # is a known property of this dataset (300 bad out of 1,000)
    assert df.shape[0] == 1000
    assert set(df["is_bad"].unique()) == {0, 1}
    assert abs(df["is_bad"].mean() - 0.30) < 0.001


def test_model_trains_and_beats_guessing():
    df = load_data()
    X = df.drop(columns=["is_bad"])
    y = df["is_bad"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.30, random_state=42, stratify=y
    )
    model = build_model()
    model.fit(X_train, y_train)
    auc = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
    # 0.5 would be coin flipping, 1.0 would be perfect (and suspicious
    # on data like this). I just check it lands in the sane range.
    assert 0.5 < auc < 1.0


def test_cutoff_table_approval_rate_rises_as_cutoff_rises():
    # the cutoff is a risk ceiling: raise it and the lender gets more
    # lenient, so the approval rate can only go up, never down
    y_true = np.array([0, 1, 0, 1, 0, 0, 1, 0])
    y_prob = np.array([0.1, 0.8, 0.35, 0.55, 0.2, 0.45, 0.9, 0.05])
    sweep = cutoff_sweep(y_true, y_prob)
    rates = sweep["approval_rate"].tolist()
    assert rates == sorted(rates)
