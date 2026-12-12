"""
data_cleaning.py
----------------
Cleans and prepares the raw HR dataset for analysis.

Steps
  1. Load raw data
  2. Check missing values
  3. Standardise text (whitespace / casing)
  4. Identify and remove duplicates
  5. Validate numerical and categorical values, and logical consistency
  6. Handle missing values
  7. Create helper columns for analysis (age group, tenure group, attrition flag)
  8. Save cleaned data

Run:  python data_cleaning.py   (after generate_data.py)
"""

from pathlib import Path

import numpy as np
import pandas as pd

RAW_PATH = Path("data") / "hr_workforce_dataset.csv"
CLEAN_PATH = Path("data") / "hr_workforce_cleaned.csv"

# Valid values used for validation
VALID_GENDER = {"Male", "Female"}
VALID_DEPARTMENTS = {"Sales", "Research & Development", "Human Resources",
                     "Finance", "Information Technology", "Marketing"}
VALID_EDUCATION = {"High School", "Diploma", "Bachelor", "Master", "Doctorate"}
VALID_MARITAL = {"Single", "Married", "Divorced"}
VALID_YES_NO = {"Yes", "No"}
LIKERT_COLUMNS = ["Job_Satisfaction", "Environment_Satisfaction",
                  "Performance_Rating", "Work_Life_Balance"]


def section(title: str) -> None:
    print(f"\n{'=' * 60}\n{title}\n{'=' * 60}")


# --------------------------------------------------------------------------- #
# Individual cleaning steps
# --------------------------------------------------------------------------- #
def check_missing(df: pd.DataFrame) -> None:
    section("MISSING VALUES")
    missing = df.isna().sum()
    missing = missing[missing > 0]
    if missing.empty:
        print("No missing values found.")
    else:
        print(pd.DataFrame({"missing": missing, "pct": (missing / len(df) * 100).round(2)}))


def standardise_text(df: pd.DataFrame) -> pd.DataFrame:
    """Trim whitespace and apply consistent title-case to categorical text."""
    section("STANDARDISING TEXT")
    text_cols = ["Employee_ID", "Gender", "Department", "Job_Role", "Education",
                 "Marital_Status", "Overtime", "Attrition"]
    for col in text_cols:
        before = df[col].dropna().astype(str)
        cleaned = before.str.strip()
        if col not in ("Employee_ID", "Department", "Job_Role", "Education"):
            cleaned = cleaned.str.title()
        elif col == "Department":
            # Keep "&" and capitalisation of words like "Research & Development"
            cleaned = cleaned.str.replace(r"\s+", " ", regex=True)
        changed = (before != cleaned).sum()
        df.loc[cleaned.index, col] = cleaned
        print(f"{col:<18} values changed: {changed}")
    return df


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    section("DUPLICATES")
    full_dupes = df.duplicated().sum()
    print(f"Exact duplicate rows: {full_dupes}")
    df = df.drop_duplicates().copy()
    id_dupes = df["Employee_ID"].duplicated().sum()
    print(f"Duplicate Employee_IDs remaining: {id_dupes}")
    if id_dupes:
        df = df.drop_duplicates(subset="Employee_ID", keep="first").copy()
    print(f"Rows after removing duplicates: {len(df):,}")
    return df


def validate(df: pd.DataFrame) -> pd.DataFrame:
    """Validate categorical values, numeric ranges and logical consistency."""
    section("VALIDATION")
    issues = {}

    # Categorical validity (NaN allowed here; handled later)
    checks = {
        "Gender": VALID_GENDER, "Department": VALID_DEPARTMENTS,
        "Education": VALID_EDUCATION, "Marital_Status": VALID_MARITAL,
        "Overtime": VALID_YES_NO, "Attrition": VALID_YES_NO,
    }
    for col, valid in checks.items():
        issues[f"{col}: invalid category"] = (~df[col].isin(valid) & df[col].notna()).sum()

    # Numeric ranges
    numeric = pd.DataFrame({
        "Age": pd.to_numeric(df["Age"], errors="coerce"),
        "Monthly_Income": pd.to_numeric(df["Monthly_Income"], errors="coerce"),
        "Years_At_Company": pd.to_numeric(df["Years_At_Company"], errors="coerce"),
        "Total_Working_Years": pd.to_numeric(df["Total_Working_Years"], errors="coerce"),
        "Training_Times_Last_Year": pd.to_numeric(df["Training_Times_Last_Year"], errors="coerce"),
    })
    issues["Age outside 18-65"] = (~numeric["Age"].between(18, 65)).sum()
    issues["Monthly_Income <= 0"] = (numeric["Monthly_Income"] <= 0).sum()
    issues["Negative years values"] = ((numeric[["Years_At_Company", "Total_Working_Years"]] < 0).any(axis=1)).sum()
    for col in LIKERT_COLUMNS:
        vals = pd.to_numeric(df[col], errors="coerce")
        issues[f"{col} outside 1-4"] = (~vals.between(1, 4) & vals.notna()).sum()

    # Logical consistency
    issues["Years_At_Company > Total_Working_Years"] = (
        numeric["Years_At_Company"] > numeric["Total_Working_Years"]).sum()
    issues["Total_Working_Years > Age - 16"] = (
        numeric["Total_Working_Years"] > numeric["Age"] - 16).sum()

    for name, count in issues.items():
        print(f"{name:<45} {count}")

    total = sum(issues.values())
    if total:
        print(f"\n{total} problem(s) found - removing affected rows.")
    else:
        print("\nAll validation checks passed.")

    # Remove any rows that violate hard rules (none expected for this data)
    bad = (
        ~numeric["Age"].between(18, 65)
        | (numeric["Monthly_Income"] <= 0)
        | (numeric["Years_At_Company"] > numeric["Total_Working_Years"])
        | (numeric["Total_Working_Years"] > numeric["Age"] - 16)
    )
    for col, valid in checks.items():
        bad |= ~df[col].isin(valid) & df[col].notna()
    return df.loc[~bad].copy()


def handle_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Impute missing values using simple, explainable rules."""
    section("HANDLING MISSING VALUES")

    # Convert numeric columns (they may be 'object' after loading mixed data)
    num_cols = ["Age", "Monthly_Income", "Years_At_Company", "Total_Working_Years",
                "Training_Times_Last_Year"] + LIKERT_COLUMNS
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Monthly income -> median income of the same job role
    n = df["Monthly_Income"].isna().sum()
    df["Monthly_Income"] = df["Monthly_Income"].fillna(
        df.groupby("Job_Role")["Monthly_Income"].transform("median"))
    print(f"Monthly_Income imputed with job-role median: {n}")

    # Education -> most common value (mode)
    n = df["Education"].isna().sum()
    df["Education"] = df["Education"].fillna(df["Education"].mode()[0])
    print(f"Education imputed with mode: {n}")

    # Likert-scale columns -> median (keeps value on the 1-4 scale)
    for col in LIKERT_COLUMNS:
        n = df[col].isna().sum()
        if n:
            df[col] = df[col].fillna(df[col].median())
            print(f"{col} imputed with median: {n}")

    # Anything still missing in other columns -> drop (should be nothing)
    remaining = df.isna().sum().sum()
    if remaining:
        df = df.dropna()
        print(f"Dropped rows with other missing values; remaining NaNs were {remaining}")
    print(f"Missing values left: {df.isna().sum().sum()}")
    return df


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create helper columns used by the analysis and dashboard."""
    df["Age_Group"] = pd.cut(
        df["Age"], bins=[17, 24, 34, 44, 54, 100],
        labels=["18-24", "25-34", "35-44", "45-54", "55+"])
    df["Tenure_Group"] = pd.cut(
        df["Years_At_Company"], bins=[-1, 1, 3, 5, 10, 100],
        labels=["0-1 yrs", "2-3 yrs", "4-5 yrs", "6-10 yrs", "10+ yrs"])
    df["Attrition_Flag"] = (df["Attrition"] == "Yes").astype(int)
    return df


def set_dtypes(df: pd.DataFrame) -> pd.DataFrame:
    int_cols = ["Age", "Monthly_Income", "Years_At_Company", "Total_Working_Years",
                "Training_Times_Last_Year"] + LIKERT_COLUMNS
    df[int_cols] = df[int_cols].round().astype(int)
    return df


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def clean(raw_path: Path = RAW_PATH, clean_path: Path = CLEAN_PATH) -> pd.DataFrame:
    df = pd.read_csv(raw_path)
    print(f"Loaded {len(df):,} rows x {df.shape[1]} columns from {raw_path}")

    check_missing(df)
    df = standardise_text(df)
    df = remove_duplicates(df)
    df = validate(df)
    df = handle_missing(df)
    df = set_dtypes(df)
    df = add_features(df)
    df = df.sort_values("Employee_ID").reset_index(drop=True)

    section("RESULT")
    print(f"Final dataset: {len(df):,} rows x {df.shape[1]} columns")
    df.to_csv(clean_path, index=False)
    print(f"Saved to {clean_path}")
    return df


if __name__ == "__main__":
    clean()
