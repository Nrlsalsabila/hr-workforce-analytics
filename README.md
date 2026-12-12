# 👥 HR Workforce Analytics Dashboard

An end-to-end data analytics project: **synthetic HR data generation → data cleaning → exploratory analysis → interactive Streamlit dashboard**.
Built to demonstrate skills in Python, Pandas, data visualisation (Plotly), business intelligence and analytical reporting.

> **Note:** All employee data is **synthetically generated**. No real personal data is used, and patterns in the data reflect the generator's design, not any real organisation.

---

## 📌 Project Objective

Analyse employee demographics, workforce distribution, attrition, compensation, job satisfaction and performance through an interactive dashboard that lets HR stakeholders filter and explore the data.

## 🧰 Tech Stack

| Area | Tools |
|------|-------|
| Language | Python 3.10+ |
| Data processing | Pandas, NumPy |
| Visualisation | Plotly |
| Dashboard | Streamlit |

## 📁 Project Structure

```
hr-workforce-analytics/
├── data/
│   ├── hr_workforce_dataset.csv     # raw synthetic data (with injected quality issues)
│   └── hr_workforce_cleaned.csv     # cleaned, analysis-ready data
├── generate_data.py                 # synthetic dataset generator
├── data_cleaning.py                 # cleaning & validation pipeline
├── analysis.py                      # reusable EDA functions + console report
├── app.py                           # Streamlit dashboard
├── requirements.txt
└── README.md
```

## 🚀 Getting Started

```bash
# 1. (Optional) create a virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate the raw dataset  ->  data/hr_workforce_dataset.csv
python generate_data.py

# 4. Clean the dataset         ->  data/hr_workforce_cleaned.csv
python data_cleaning.py

# 5. (Optional) print the full EDA report
python analysis.py

# 6. Launch the dashboard
streamlit run app.py
```

The generated CSV files are already included, so you can jump straight to step 6.

## 🧪 How the Project Works

### 1. Data generation (`generate_data.py`)
Creates 2,500 employee records with a fixed random seed (reproducible). Relationships are logically consistent:
- `Total_Working_Years ≤ Age − 18`, and `Years_At_Company ≤ Total_Working_Years`
- Salary depends on job level, education and experience
- Overtime is more common in Sales/IT and among junior staff
- Attrition is drawn from a logistic risk model (overtime, satisfaction, pay, tenure and age influence the probability)
- A small number of duplicates, missing values and messy text entries are injected into the **raw** file so the cleaning step has real work to do

### 2. Data cleaning (`data_cleaning.py`)
- Reports missing values
- Standardises text (whitespace, casing)
- Removes duplicate records
- Validates categories, numeric ranges and logical rules
- Imputes missing values with explainable rules (job-role median income, mode for education, median for rating scales)
- Adds `Age_Group`, `Tenure_Group` and `Attrition_Flag` helper columns

### 3. Exploratory analysis (`analysis.py`)
Reusable functions (attrition rate, group summaries, correlations) shared by the console report and the dashboard so both always agree.

### 4. Dashboard (`app.py`)
| Section | Content |
|---------|---------|
| A. Workforce Overview | Total employees, average age, average monthly salary, attrition rate |
| B. Demographics | Gender split, age groups, department distribution |
| C. Attrition | By department, job role, overtime and years at company |
| D. Compensation | Average salary by department, salary distribution, salary by job role |
| E. Satisfaction & Performance | Job satisfaction, performance ratings, work-life balance, satisfaction vs attrition |

**Filters:** department, gender, job role, attrition. Every KPI and chart is calculated dynamically from the filtered data.

## 📊 Example Results (shipped dataset, seed = 42)

Calculated by `analysis.py` from `hr_workforce_cleaned.csv`:

- **2,500** employees; overall attrition rate **17.4%** (434 leavers)
- Employees working **overtime** have a **29.7%** attrition rate vs **11.8%** for those who do not
- Attrition falls as job satisfaction rises: **31.1%** (Low) → **10.0%** (Very High)
- Attrition falls with tenure: **24.4%** for 0–1 years → **7.5%** for 10+ years

Re-run `python analysis.py` for the complete report. Because the data is synthetic, these patterns demonstrate the analysis workflow rather than real-world findings.

## 🔧 Customisation

- Change dataset size or seed: `N_EMPLOYEES` and `SEED` in `generate_data.py`
- Change currency label: `CURRENCY` in `app.py`
- Add a chart: write a small function in `app.py` and call it from a section

## 🔮 Possible Improvements

- Attrition prediction model (logistic regression / random forest) with feature importance
- Deploy on Streamlit Community Cloud
- Replace synthetic data with a public HR dataset

## 📄 License

Released for educational and portfolio use.
