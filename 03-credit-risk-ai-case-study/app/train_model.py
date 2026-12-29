"""Interpretable Logistic Regression trained via gradient descent (Python 3 stdlib only)."""

import csv
import json
import math
import random
from pathlib import Path

SEED = 42
TRAIN_FRACTION = 0.70
LEARNING_RATE = 0.15
EPOCHS = 700
L2_REG = 0.001

FEATURE_NAMES = [
    "annual_income_eur",
    "debt_to_income",
    "credit_history_months",
    "credit_utilization",
    "late_payments_12m",
    "employment_tenure_months",
    "employment_stability_score",
    "loan_amount_eur",
    "loan_term_months",
]


def sigmoid(z: float) -> float:
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    data_path = base_dir / "data" / "applicants.csv"
    artifacts_dir = base_dir / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    if not data_path.exists():
        raise FileNotFoundError(f"Missing {data_path}. Run generate_data.py first.")

    with data_path.open("r", encoding="utf-8") as f:
        raw_rows = list(csv.DictReader(f))

    # Deterministic 70/30 train/test split
    indices = list(range(len(raw_rows)))
    rng = random.Random(SEED)
    rng.shuffle(indices)
    split_idx = int(len(indices) * TRAIN_FRACTION)
    train_idx = indices[:split_idx]
    test_idx = indices[split_idx:]

    def extract_xy(idxs: list) -> tuple:
        xs, ys, meta = [], [], []
        for idx in idxs:
            r = raw_rows[idx]
            xs.append([float(r[col]) for col in FEATURE_NAMES])
            ys.append(int(r["default_flag"]))
            meta.append({
                "applicant_id": r["applicant_id"],
                "segment_code": r["segment_code"],
                "loan_amount_eur": float(r["loan_amount_eur"]),
            })
        return xs, ys, meta

    x_train, y_train, _ = extract_xy(train_idx)
    x_test, y_test, test_meta = extract_xy(test_idx)

    # Fit standardization strictly on training set (leakage control)
    n_train = len(x_train)
    n_feat = len(FEATURE_NAMES)
    means = [sum(row[j] for row in x_train) / n_train for j in range(n_feat)]
    stds = []
    for j in range(n_feat):
        var = sum((row[j] - means[j]) ** 2 for row in x_train) / n_train
        stds.append(math.sqrt(var) if var > 1e-12 else 1.0)

    def standardize(rows: list) -> list:
        return [[(row[j] - means[j]) / stds[j] for j in range(n_feat)] for row in rows]

    z_train = standardize(x_train)
    z_test = standardize(x_test)

    # Train Logistic Regression with L2 regularization via batch gradient descent
    weights = [0.0] * n_feat
    bias = 0.0
    final_loss = 0.0

    for _ in range(EPOCHS):
        grad_w = [0.0] * n_feat
        grad_b = 0.0
        loss_sum = 0.0

        for i in range(n_train):
            z_i = z_train[i]
            y_i = y_train[i]
            logit = bias + sum(weights[j] * z_i[j] for j in range(n_feat))
            pred = sigmoid(logit)
            err = pred - y_i
            grad_b += err
            for j in range(n_feat):
                grad_w[j] += err * z_i[j]
            p_clip = min(1.0 - 1e-12, max(1e-12, pred))
            loss_sum -= y_i * math.log(p_clip) + (1 - y_i) * math.log(1.0 - p_clip)

        bias -= LEARNING_RATE * (grad_b / n_train)
        for j in range(n_feat):
            weights[j] -= LEARNING_RATE * ((grad_w[j] / n_train) + L2_REG * weights[j])

        final_loss = (loss_sum / n_train) + 0.5 * L2_REG * sum(w * w for w in weights)

    # Save model artifact
    model_payload = {
        "model_type": "logistic_regression_gd_l2",
        "seed": SEED,
        "train_rows": n_train,
        "test_rows": len(z_test),
        "train_default_rate": round(sum(y_train) / n_train, 4),
        "test_default_rate": round(sum(y_test) / len(y_test), 4),
        "final_train_log_loss": round(final_loss, 6),
        "features": FEATURE_NAMES,
        "means": [round(m, 6) for m in means],
        "stds": [round(s, 6) for s in stds],
        "weights": [round(w, 6) for w in weights],
        "bias": round(bias, 6),
    }
    (artifacts_dir / "model.json").write_text(json.dumps(model_payload, indent=2), encoding="utf-8")

    # Score test set & export per-feature linear log-odds contributions for reason codes
    pred_rows = []
    for i in range(len(z_test)):
        z_i = z_test[i]
        logit = bias + sum(weights[j] * z_i[j] for j in range(n_feat))
        pd_score = sigmoid(logit)
        row = {
            "applicant_id": test_meta[i]["applicant_id"],
            "segment_code": test_meta[i]["segment_code"],
            "loan_amount_eur": f"{test_meta[i]['loan_amount_eur']:.2f}",
            "actual_default": y_test[i],
            "pd_score": f"{pd_score:.6f}",
        }
        for j, fname in enumerate(FEATURE_NAMES):
            row[f"contrib_{fname}"] = f"{weights[j] * z_i[j]:.6f}"
        pred_rows.append(row)

    pred_path = artifacts_dir / "test_predictions.csv"
    with pred_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(pred_rows[0].keys()))
        writer.writeheader()
        writer.writerows(pred_rows)

    print(
        f"Trained Logistic Regression (train={n_train}, test={len(z_test)}, "
        f"train_loss={final_loss:.4f}) -> saved model.json & test_predictions.csv."
    )


if __name__ == "__main__":
    main()
