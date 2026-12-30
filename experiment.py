"""One target per synthetic card; masked prior events only."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score
from discovery import BASE, signature


def simulate(seed=732, n=6000):
    rng = np.random.default_rng(seed)
    # Hidden behaviour drives events AND outcome probability. Never model inputs.
    group = rng.choice(3, n, p=[0.90, 0.05, 0.05])
    fraud = rng.random(n) < np.choose(group, [0.025, 0.5, 0.45])
    online = rng.random(n) < np.where(fraud, 0.88, 0.62)
    secure = rng.random(n) < np.where(fraud, 0.35, 0.72)
    amount = np.round(rng.lognormal(3.9 + 0.55 * fraud, 1.02, n), 2)
    current = rng.integers(1, 101, n)
    shape = (n, 14)
    age = rng.integers(1, 10081, shape)
    merchants = rng.integers(1, 101, shape)
    amounts = rng.lognormal(3.4, 1.15, shape).round(2)
    cnp = rng.random(shape) < 0.6
    secured = rng.random(shape) < 0.67
    # Ordinary and fraudulent cards can both exhibit bursts.
    burst = (group != 0) | (rng.random(n) < 0.08)
    age[burst, :3] = rng.integers(1, 19, (burst.sum(), 3))
    cnp[burst, :3] = True
    same = (group == 1) | ((group == 0) & burst & (rng.random(n) < 0.27))
    merchants[same, :2] = current[same, None]
    amounts[same, :2] = rng.uniform(0.2, 6, (same.sum(), 2)).round(2)
    # First 4,500 precede a 30-day gap, then 1,500 later held-out cards.
    now = np.datetime64("2025-01-01T00:00") + (
        np.arange(n) * 30 + (np.arange(n) >= 4500) * 43200
    ).astype("timedelta64[m]")
    hist = dict(
        when=now[:, None] - age.astype("timedelta64[m]"),
        merchant_id=merchants,
        transaction_amt=amounts,
        cnp_flag=cnp,
        secure_flag=secured,
        mcc=merchants % 12,
    )
    target = dict(
        when=now,
        merchant_id=current,
        mcc=current % 12,
        transaction_amt=amount,
        cnp_flag=online,
        secure_flag=secure,
    )
    return hist, target, fraud.astype(int)


def aggregate(f, h, t):
    op, w, scope, online, cap = signature(f)
    age = (t["when"][:, None] - h["when"]) / np.timedelta64(1, "m")
    mask = (age > 0) & (age <= w)
    if online:
        mask &= h["cnp_flag"]
    if cap is not None:
        mask &= h["transaction_amt"] < cap
    if scope != "any":
        col = "mcc" if scope == "same_mcc" else "merchant_id"
        mask &= h[col] == t[col][:, None]
    if op == "secure_count":
        mask &= h["secure_flag"]
    if op == "sum_gbp":
        return np.where(mask, h["transaction_amt"], 0).sum(1).round(2)
    if op == "distinct_merchants":
        ids = np.sort(np.where(mask, h["merchant_id"], 0), axis=1)
        return (np.diff(ids, axis=1, prepend=0) > 0).sum(1)
    if op != "count" and op != "secure_count":
        raise ValueError("Invalid aggregate")
    return mask.sum(1)


def sample(case, f):
    if case not in ("Northlane", "Lisbon"):
        return None
    north = case == "Northlane"
    amounts = [1.2, 2.5, 486.2] if north else [38, 42, 35, 46]
    shops = [1, 1, 1] if north else [1, 2, 3, 4]
    times = (
        ["08:41", "08:44", "08:48"] if north else ["21:12", "21:16", "21:19", "21:24"]
    )
    rows = pd.DataFrame(
        dict(
            when=pd.to_datetime(["2025-06-02 " + x for x in times]),
            merchant_id=shops,
            transaction_amt=amounts,
            mcc=np.array(shops) % 12,
            cnp_flag=True,
            secure_flag=False,
        )
    )
    h = {k: v.to_numpy()[None, :] for k, v in rows.items()}
    t = {k: v[:, -1] for k, v in h.items()}
    return rows, float(aggregate(f, h, t)[0])


def fit(frame, y, k):
    import shap

    split = 4500
    scaler = StandardScaler().fit(frame.iloc[:split])
    train = scaler.transform(frame.iloc[:split])
    test = scaler.transform(frame.iloc[split:])
    model = LogisticRegression(max_iter=500).fit(train, y[:split])
    scores = model.predict_proba(test)[:, 1]
    chosen = np.argsort(-scores, kind="stable")[:k]
    hits = set(int(i) for i in chosen if y[split + i])
    # Identical training background for both models, never from the test set.
    exp = shap.LinearExplainer(model, shap.maskers.Independent(train[:100]))(test)
    np.testing.assert_allclose(
        exp.base_values + exp.values.sum(1), model.decision_function(test), atol=1e-6
    )
    return dict(
        hits=hits,
        ap=average_precision_score(y[split:], scores),
        scores=scores,
        effects=pd.DataFrame(exp.values, columns=frame.columns),
    )


def compare(name, f, registered, k=100):
    h, t, y = simulate()
    x = pd.DataFrame(
        {c: t[c].astype(float) for c in ("transaction_amt", "cnp_flag", "secure_flag")}
    )
    for key, sig in BASE.items():
        x[key] = aggregate(
            dict(
                zip(
                    ("aggregation", "minutes", "scope", "online_only", "under_gbp"), sig
                )
            ),
            h,
            t,
        )
    for key, formula in registered.items():
        x[key] = aggregate(formula, h, t)
    values = aggregate(f, h, t)
    if np.unique(values[:4500]).size < 2:
        raise ValueError("No training variation. Try a different proposal.")
    if any(np.array_equal(values[:4500], x[c].values[:4500]) for c in x):
        raise ValueError(
            "Candidate duplicates a baseline column on the training sample."
        )
    a = fit(x, y, k)
    x[name] = values
    b = fit(x, y, k)
    return a, b, int(y[4500:].sum()), values[4500:]
