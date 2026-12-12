"""
analysis.py
-----------
Exploratory Data Analysis (EDA) for the HR workforce dataset.

Every function here is reusable: app.py imports them so the dashboard and the
console report use exactly the same calculations. Nothing is hard-coded -
all numbers are computed from the data.

Run:  python analysis.py      (prints a full EDA report to the console)
"""

from pathlib import Path

import pandas as pd

_BASE = Path(__file__).resolve().parent


def _find_clean_path() -> Path:
    """Look for the cleaned CSV in data/ first, then next to this file."""
    for candidate in (_BASE / "data" / "hr_workforce_cleaned.csv",
                      _BASE / "hr_workforce_cleaned.csv"):
        if candidate.exists():
            return candidate
    return _BASE / "data" / "hr_workforce_cleaned.csv"


CLEAN_PATH = _find_clean_path()

AGE_ORDER = ["18-24", "25-34", "35-44", "45-54", "55+"]
TENURE_ORDER = ["0-1 yrs", "2-3 yrs", "4-5 yrs", "6-10 yrs", "10+ yrs"]
SATISFACTION_LABELS = {1: "Low", 2: "Medium", 3: "High", 4: "Very High"}
PERFORMANCE_LABELS = {1: "Low", 2: "Good", 3: "Excellent", 4: "Outstanding"}
WLB_LABELS = {1: "Bad", 2: "Good", 3: "Better", 4: "Best"}


# --------------------------------------------------------------------------- #
# Loading
# --------------------------------------------------------------------------- #
def load_data(path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Load the cleaned dataset and restore ordered categories."""
    df = pd.read_csv(path)
    df["Age_Group"] = pd.Categorical(df["Age_Group"], AGE_ORDER, ordered=True)
    df["Tenure_Group"] = pd.Categorical(df["Tenure_Group"], TENURE_ORDER, ordered=True)
    return df


# --------------------------------------------------------------------------- #
# Core metrics
# --------------------------------------------------------------------------- #
def attrition_rate(df: pd.DataFrame) -> float:
    """Overall attrition rate in percent."""
    return df["Attrition_Flag"].mean() * 100 if len(df) else 0.0


def kpis(df: pd.DataFrame) -> dict:
    """Headline workforce KPIs."""
    return {
        "total_employees": len(df),
        "average_age": df["Age"].mean() if len(df) else 0.0,
        "average_income": df["Monthly_Income"].mean() if len(df) else 0.0,
        "attrition_rate": attrition_rate(df),
    }


def rate_by(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Headcount, leavers and attrition rate (%) for each value of `column`."""
    out = (df.groupby(column, observed=True)
             .agg(Employees=("Employee_ID", "count"),
                  Leavers=("Attrition_Flag", "sum"),
                  Attrition_Rate=("Attrition_Flag", lambda s: s.mean() * 100))
             .reset_index())
    return out


def count_by(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Simple headcount per category."""
    out = df[column].value_counts().rename_axis(column).reset_index(name="Employees")
    return out


def avg_income_by(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Average and median monthly income per category."""
    return (df.groupby(column, observed=True)["Monthly_Income"]
              .agg(Average_Income="mean", Median_Income="median")
              .reset_index())


def satisfaction_vs_attrition(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Attrition rate for each satisfaction / balance score (1-4)."""
    return rate_by(df, column).sort_values(column)


def correlation_with_attrition(df: pd.DataFrame) -> pd.Series:
    """Correlation of numeric columns with the attrition flag."""
    numeric = df.select_dtypes("number").drop(columns=["Attrition_Flag"])
    return numeric.corrwith(df["Attrition_Flag"]).sort_values()


# --------------------------------------------------------------------------- #
# Console EDA report
# --------------------------------------------------------------------------- #
def heading(text: str) -> None:
    print(f"\n{'=' * 64}\n{text}\n{'=' * 64}")


def show(frame: pd.DataFrame) -> None:
    print(frame.round(2).to_string(index=False))


def run_eda(df: pd.DataFrame) -> None:
    k = kpis(df)

    heading("1. DATASET OVERVIEW")
    print(f"Employees: {k['total_employees']:,}   Columns: {df.shape[1]}")
    print(f"Average age: {k['average_age']:.1f}   "
          f"Average monthly income: {k['average_income']:,.0f}")
    print(df.describe().round(2).T[["mean", "std", "min", "max"]])

    heading("2. EMPLOYEE DISTRIBUTION BY DEPARTMENT")
    show(count_by(df, "Department").assign(
        Share_Pct=lambda d: d["Employees"] / d["Employees"].sum() * 100))

    heading("3. GENDER AND AGE DISTRIBUTION")
    show(count_by(df, "Gender").assign(
        Share_Pct=lambda d: d["Employees"] / d["Employees"].sum() * 100))
    print()
    show(df["Age_Group"].value_counts().reindex(AGE_ORDER)
           .rename_axis("Age_Group").reset_index(name="Employees"))

    heading("4. AVERAGE SALARY BY DEPARTMENT")
    show(avg_income_by(df, "Department").sort_values("Average_Income", ascending=False))

    heading("5. OVERALL ATTRITION RATE")
    print(f"Attrition rate: {k['attrition_rate']:.2f}%  "
          f"({int(df['Attrition_Flag'].sum()):,} of {len(df):,} employees)")

    heading("6. ATTRITION BY DEPARTMENT")
    show(rate_by(df, "Department").sort_values("Attrition_Rate", ascending=False))

    heading("7. ATTRITION BY JOB ROLE")
    show(rate_by(df, "Job_Role").sort_values("Attrition_Rate", ascending=False))

    heading("8. OVERTIME VS ATTRITION")
    show(rate_by(df, "Overtime"))

    heading("9. JOB SATISFACTION DISTRIBUTION")
    sat = count_by(df, "Job_Satisfaction").sort_values("Job_Satisfaction")
    sat["Label"] = sat["Job_Satisfaction"].map(SATISFACTION_LABELS)
    sat["Share_Pct"] = sat["Employees"] / sat["Employees"].sum() * 100
    show(sat)
    print("\nAttrition rate by job satisfaction score:")
    show(satisfaction_vs_attrition(df, "Job_Satisfaction"))

    heading("10. PERFORMANCE DISTRIBUTION")
    perf = count_by(df, "Performance_Rating").sort_values("Performance_Rating")
    perf["Label"] = perf["Performance_Rating"].map(PERFORMANCE_LABELS)
    perf["Share_Pct"] = perf["Employees"] / perf["Employees"].sum() * 100
    show(perf)

    heading("11. YEARS AT COMPANY VS ATTRITION")
    show(rate_by(df, "Tenure_Group"))

    heading("12. CORRELATION WITH ATTRITION (numeric features)")
    print(correlation_with_attrition(df).round(3).to_string())

    print("\nNote: all figures above are calculated from the dataset. "
          "Because the data is synthetic, patterns reflect the generator's "
          "design and do not describe any real organisation.")


if __name__ == "__main__":
    run_eda(load_data())
