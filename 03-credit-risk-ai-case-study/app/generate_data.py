"""Synthetic credit-risk applicant dataset generator (Python 3 stdlib only)."""

import csv
import math
import random
from pathlib import Path

SEED = 42
N_APPLICANTS = 2000


def sigmoid(z: float) -> float:
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


def main() -> None:
    rng = random.Random(SEED)
    base_dir = Path(__file__).resolve().parent
    data_dir = base_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    default_count = 0

    for i in range(1, N_APPLICANTS + 1):
        applicant_id = f"applicant_{i:04d}"
        segment_code = rng.choices(["A", "B", "C"], weights=[0.50, 0.30, 0.20], k=1)[0]

        annual_income = round(min(95000.0, max(12000.0, rng.lognormvariate(10.25, 0.42))), 2)
        debt_to_income = round(min(0.72, max(0.05, rng.betavariate(2.2, 4.5) * 0.75)), 4)
        credit_history_months = rng.randint(6, 240)
        credit_utilization = round(min(0.98, max(0.02, rng.betavariate(2.0, 3.2))), 4)
        late_payments_12m = rng.choices([0, 1, 2, 3, 4, 5], weights=[0.66, 0.18, 0.08, 0.04, 0.025, 0.015], k=1)[0]
        employment_stability_score = rng.choices([0, 1, 2], weights=[0.18, 0.27, 0.55], k=1)[0]
        employment_tenure_months = rng.randint(1, min(240, max(6, credit_history_months)))
        loan_amount = round(rng.uniform(1500.0, 35000.0), 2)
        loan_term_months = rng.choice([12, 24, 36, 48, 60])

        loan_to_income = loan_amount / annual_income

        # Structural log-odds of default calibrated for ~10% base rate (independent of segment_code)
        logit = (
            -2.65
            + 3.10 * (debt_to_income - 0.25)
            + 2.20 * (credit_utilization - 0.35)
            + 0.75 * late_payments_12m
            - 0.010 * (credit_history_months - 60)
            - 0.008 * (employment_tenure_months - 36)
            - 0.45 * employment_stability_score
            + 1.35 * (loan_to_income - 0.40)
            - 0.018 * ((annual_income - 30000.0) / 1000.0)
            + rng.gauss(0.0, 0.35)
        )
        p_default = sigmoid(logit)
        default_flag = 1 if rng.random() < p_default else 0
        default_count += default_flag

        rows.append({
            "applicant_id": applicant_id,
            "segment_code": segment_code,
            "annual_income_eur": f"{annual_income:.2f}",
            "debt_to_income": f"{debt_to_income:.4f}",
            "credit_history_months": credit_history_months,
            "credit_utilization": f"{credit_utilization:.4f}",
            "late_payments_12m": late_payments_12m,
            "employment_tenure_months": employment_tenure_months,
            "employment_stability_score": employment_stability_score,
            "loan_amount_eur": f"{loan_amount:.2f}",
            "loan_term_months": loan_term_months,
            "default_flag": default_flag,
        })

    out_path = data_dir / "applicants.csv"
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    base_rate = (default_count / N_APPLICANTS) * 100.0
    print(f"Generated {N_APPLICANTS} synthetic applicants -> {out_path} (defaults={default_count}, base_rate={base_rate:.2f}%).")


if __name__ == "__main__":
    main()
