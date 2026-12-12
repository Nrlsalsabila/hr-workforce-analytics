"""
generate_data.py
----------------
Generates a realistic SYNTHETIC HR workforce dataset (no real personal data).

Design notes
~~~~~~~~~~~~
* Logical relationships are enforced:
    - Total_Working_Years <= Age - 18
    - Years_At_Company    <= Total_Working_Years
    - Monthly_Income depends on job level, education and experience
* Attrition is drawn from a logistic model so that realistic patterns appear
  (overtime, low satisfaction, low pay, short tenure and young age raise risk).
  The patterns are *built into the generator*; any conclusion about them in
  the project is still calculated from the resulting data (see analysis.py).
* A few deliberate data-quality issues (duplicates, missing values, messy text)
  are injected into the RAW file so that data_cleaning.py has real work to do.

Run:  python generate_data.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# 1. Configuration
# --------------------------------------------------------------------------- #
SEED = 42
N_EMPLOYEES = 2500
OUTPUT_PATH = Path("data") / "hr_workforce_dataset.csv"

# Department -> (share of workforce, {job role: (level 1-5, relative weight)})
DEPARTMENTS = {
    "Sales": (0.24, {
        "Sales Executive": (2, 0.55),
        "Sales Representative": (1, 0.30),
        "Sales Manager": (4, 0.15),
    }),
    "Research & Development": (0.28, {
        "Research Scientist": (2, 0.35),
        "Laboratory Technician": (1, 0.30),
        "Research Director": (5, 0.10),
        "Manufacturing Director": (4, 0.12),
        "Healthcare Representative": (3, 0.13),
    }),
    "Human Resources": (0.07, {
        "HR Executive": (2, 0.50),
        "HR Manager": (4, 0.20),
        "HR Assistant": (1, 0.30),
    }),
    "Finance": (0.11, {
        "Financial Analyst": (2, 0.50),
        "Accountant": (2, 0.30),
        "Finance Manager": (4, 0.20),
    }),
    "Information Technology": (0.18, {
        "Software Engineer": (3, 0.45),
        "Data Analyst": (2, 0.25),
        "IT Support Specialist": (1, 0.20),
        "IT Manager": (4, 0.10),
    }),
    "Marketing": (0.12, {
        "Marketing Executive": (2, 0.55),
        "Content Specialist": (1, 0.30),
        "Marketing Manager": (4, 0.15),
    }),
}

# Base monthly salary (RM) per job level
LEVEL_BASE_INCOME = {1: 3200, 2: 4800, 3: 7000, 4: 11000, 5: 16500}

EDUCATION_LEVELS = ["High School", "Diploma", "Bachelor", "Master", "Doctorate"]
EDUCATION_PROBS = [0.10, 0.18, 0.46, 0.22, 0.04]
EDU_INCOME_BONUS = {"High School": 0.90, "Diploma": 0.95, "Bachelor": 1.00,
                    "Master": 1.12, "Doctorate": 1.25}

MARITAL_STATUS = ["Single", "Married", "Divorced"]


def sigmoid(x: np.ndarray) -> np.ndarray:
    """Logistic function used to turn a risk score into a probability."""
    return 1 / (1 + np.exp(-x))


# --------------------------------------------------------------------------- #
# 2. Dataset generation
# --------------------------------------------------------------------------- #
def generate_dataset(n: int = N_EMPLOYEES, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # --- Demographics ------------------------------------------------------ #
    age = np.clip(rng.normal(37, 9, n).round(), 20, 60).astype(int)
    gender = rng.choice(["Male", "Female"], n, p=[0.54, 0.46])
    education = rng.choice(EDUCATION_LEVELS, n, p=EDUCATION_PROBS)
    marital = np.where(
        age < 27,
        rng.choice(MARITAL_STATUS, n, p=[0.80, 0.18, 0.02]),
        np.where(
            age < 40,
            rng.choice(MARITAL_STATUS, n, p=[0.35, 0.58, 0.07]),
            rng.choice(MARITAL_STATUS, n, p=[0.15, 0.68, 0.17]),
        ),
    )

    # --- Department and job role ------------------------------------------ #
    dept_names = list(DEPARTMENTS)
    dept_probs = np.array([DEPARTMENTS[d][0] for d in dept_names])
    department = rng.choice(dept_names, n, p=dept_probs / dept_probs.sum())

    job_role, job_level = [], []
    for d in department:
        roles = DEPARTMENTS[d][1]
        names = list(roles)
        weights = np.array([roles[r][1] for r in names])
        role = rng.choice(names, p=weights / weights.sum())
        job_role.append(role)
        job_level.append(roles[role][0])
    job_role = np.array(job_role)
    job_level = np.array(job_level)

    # --- Experience (logically consistent) -------------------------------- #
    # Senior levels need more experience; nobody starts work before 18.
    max_work_years = np.maximum(age - 18, 0)
    min_exp_for_level = {1: 0, 2: 1, 3: 4, 4: 8, 5: 12}
    base_exp = rng.gamma(shape=4, scale=2.6, size=n) + np.array(
        [min_exp_for_level[l] for l in job_level]
    ) * 0.6
    total_working_years = np.minimum(base_exp.round(), max_work_years).astype(int)

    # Years at company: fraction of career, with a long tail of short tenures
    tenure_fraction = rng.beta(1.6, 2.6, n)
    years_at_company = np.minimum(
        (total_working_years * tenure_fraction).round(), total_working_years
    ).astype(int)

    # --- Compensation ------------------------------------------------------ #
    base = np.array([LEVEL_BASE_INCOME[l] for l in job_level], dtype=float)
    edu_factor = np.array([EDU_INCOME_BONUS[e] for e in education])
    exp_factor = 1 + 0.018 * total_working_years
    noise = rng.normal(1.0, 0.10, n)
    monthly_income = (base * edu_factor * exp_factor * noise).round(-1)
    monthly_income = np.clip(monthly_income, 2500, 30000).astype(int)

    # --- Work conditions --------------------------------------------------- #
    # Overtime is more common in Sales / IT and for junior staff
    overtime_prob = np.full(n, 0.26)
    overtime_prob += np.where(np.isin(department, ["Sales", "Information Technology"]), 0.07, 0)
    overtime_prob += np.where(job_level <= 2, 0.04, 0)
    overtime = np.where(rng.random(n) < overtime_prob, "Yes", "No")

    training = np.clip(rng.poisson(2.8, n), 0, 6)

    # --- Satisfaction and performance (1 = Low ... 4 = Very High) --------- #
    def likert(p):
        return rng.choice([1, 2, 3, 4], n, p=p)

    job_sat = likert([0.15, 0.20, 0.35, 0.30])
    env_sat = likert([0.16, 0.20, 0.34, 0.30])
    wlb = likert([0.06, 0.24, 0.52, 0.18])
    # Overtime workers report somewhat worse work-life balance
    shift = (overtime == "Yes") & (rng.random(n) < 0.35)
    wlb = np.where(shift, np.maximum(wlb - 1, 1), wlb)

    performance = rng.choice([1, 2, 3, 4], n, p=[0.02, 0.06, 0.70, 0.22])
    # Highly satisfied employees skew slightly towards better ratings
    bump = (job_sat == 4) & (rng.random(n) < 0.10) & (performance == 3)
    performance = np.where(bump, 4, performance)

    # --- Attrition (logistic risk model) ----------------------------------- #
    income_z = (monthly_income - pd.Series(monthly_income).groupby(job_level).transform("mean").values) \
        / pd.Series(monthly_income).groupby(job_level).transform("std").values
    score = (
        -1.80
        + 1.05 * (overtime == "Yes")
        - 0.38 * (job_sat - 2.5)
        - 0.25 * (env_sat - 2.5)
        - 0.22 * (wlb - 2.5)
        - 0.30 * income_z
        - 0.060 * np.minimum(years_at_company, 15)
        - 0.025 * (age - 37)
        + 0.25 * (marital == "Single")
        + 0.18 * (training <= 1)
    )
    attrition_prob = sigmoid(score)
    attrition = np.where(rng.random(n) < attrition_prob, "Yes", "No")

    df = pd.DataFrame({
        "Employee_ID": [f"EMP{100000 + i}" for i in range(1, n + 1)],
        "Age": age,
        "Gender": gender,
        "Department": department,
        "Job_Role": job_role,
        "Education": education,
        "Marital_Status": marital,
        "Monthly_Income": monthly_income,
        "Years_At_Company": years_at_company,
        "Total_Working_Years": total_working_years,
        "Overtime": overtime,
        "Job_Satisfaction": job_sat,
        "Environment_Satisfaction": env_sat,
        "Performance_Rating": performance,
        "Work_Life_Balance": wlb,
        "Training_Times_Last_Year": training,
        "Attrition": attrition,
    })
    return df


def inject_quality_issues(df: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Add a small number of realistic data-quality problems to the RAW file."""
    rng = np.random.default_rng(seed + 1)
    df = df.copy()
    n = len(df)

    # 1. Missing values (~0.5% of rows in a few columns)
    for col in ["Monthly_Income", "Job_Satisfaction", "Education"]:
        idx = rng.choice(n, size=max(3, int(n * 0.005)), replace=False)
        df[col] = df[col].astype("object")
        df.loc[idx, col] = np.nan

    # 2. Messy text (extra spaces / inconsistent casing)
    idx = rng.choice(n, size=25, replace=False)
    df.loc[idx, "Gender"] = df.loc[idx, "Gender"].str.lower()
    idx = rng.choice(n, size=20, replace=False)
    df.loc[idx, "Department"] = " " + df.loc[idx, "Department"] + " "

    # 3. Exact duplicate rows (~1%)
    dupes = df.sample(n=int(n * 0.01), random_state=seed)
    df = pd.concat([df, dupes], ignore_index=True)

    return df.sample(frac=1, random_state=seed).reset_index(drop=True)


# --------------------------------------------------------------------------- #
# 3. Main
# --------------------------------------------------------------------------- #
def main() -> None:
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    clean_df = generate_dataset()
    raw_df = inject_quality_issues(clean_df)
    raw_df.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved {len(raw_df):,} raw records to {OUTPUT_PATH}")
    print(f"(includes injected duplicates / missing values for the cleaning step)")


if __name__ == "__main__":
    main()
