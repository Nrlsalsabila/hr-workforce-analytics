"""
app.py
------
Interactive HR Workforce Analytics Dashboard (Streamlit + Plotly).

Run:  streamlit run app.py

All KPIs and charts are calculated dynamically from data/hr_workforce_cleaned.csv
using the functions in analysis.py, and they update with the sidebar filters.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analysis as an

# --------------------------------------------------------------------------- #
# 1. Page setup and constants
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="HR Workforce Analytics", page_icon="👥", layout="wide")

CURRENCY = "RM"  # change to "$" etc. if you prefer
COLOR_ATTRITION = {"Yes": "#E4572E", "No": "#4C78A8"}
COLOR_PRIMARY = "#4C78A8"
COLOR_ALERT = "#E4572E"

st.markdown(
    """
    <style>
        .block-container {padding-top: 1.5rem;}
        div[data-testid="stMetric"] {
            background-color: rgba(76, 120, 168, 0.08);
            border: 1px solid rgba(76, 120, 168, 0.25);
            padding: 14px 18px; border-radius: 10px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------- #
# 2. Data loading and filters
# --------------------------------------------------------------------------- #
@st.cache_data
def get_data() -> pd.DataFrame:
    return an.load_data()


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar filters and return the filtered dataframe."""
    st.sidebar.header("🔎 Filters")

    departments = sorted(df["Department"].unique())
    sel_dept = st.sidebar.multiselect("Department", departments, default=departments)

    genders = sorted(df["Gender"].unique())
    sel_gender = st.sidebar.multiselect("Gender", genders, default=genders)

    # Job roles shown depend on the selected departments
    roles = sorted(df.loc[df["Department"].isin(sel_dept), "Job_Role"].unique())
    sel_roles = st.sidebar.multiselect("Job Role", roles, default=roles)

    sel_attr = st.sidebar.radio("Attrition", ["All", "Yes (left)", "No (stayed)"])

    mask = (df["Department"].isin(sel_dept)
            & df["Gender"].isin(sel_gender)
            & df["Job_Role"].isin(sel_roles))
    if sel_attr.startswith("Yes"):
        mask &= df["Attrition"] == "Yes"
    elif sel_attr.startswith("No"):
        mask &= df["Attrition"] == "No"

    st.sidebar.markdown("---")
    st.sidebar.caption(f"Showing **{mask.sum():,}** of {len(df):,} employees")
    if sel_attr != "All":
        st.sidebar.caption("Note: filtering on Attrition makes the attrition "
                           "rate 100% or 0% by definition.")
    st.sidebar.caption("Data is synthetic and generated for portfolio use.")
    return df[mask]


# --------------------------------------------------------------------------- #
# 3. Chart helpers
# --------------------------------------------------------------------------- #
def style(fig: go.Figure, height: int = 360) -> go.Figure:
    """Apply a consistent look to every figure."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10),
                      title_font_size=16, legend_title_text="")
    return fig


def bar_rate(data: pd.DataFrame, x: str, title: str, horizontal: bool = False,
             height: int = 360) -> go.Figure:
    """Bar chart of attrition rate (%) for each category in column x."""
    rate = an.rate_by(data, x)
    if horizontal:
        rate = rate.sort_values("Attrition_Rate")
        fig = px.bar(rate, x="Attrition_Rate", y=x, orientation="h",
                     hover_data=["Employees", "Leavers"], title=title)
    else:
        fig = px.bar(rate, x=x, y="Attrition_Rate",
                     hover_data=["Employees", "Leavers"], title=title)
    fig.update_traces(marker_color=COLOR_ALERT, texttemplate="%{x:.1f}%" if horizontal
                      else "%{y:.1f}%", textposition="outside")
    fig.update_layout(xaxis_title="Attrition rate (%)" if horizontal else None,
                      yaxis_title=None if horizontal else "Attrition rate (%)")
    return style(fig, height)


def bar_count(data: pd.DataFrame, x: str, title: str, order=None,
              height: int = 340) -> go.Figure:
    counts = data[x].value_counts().rename_axis(x).reset_index(name="Employees")
    if order is not None:
        counts[x] = pd.Categorical(counts[x], order, ordered=True)
        counts = counts.sort_values(x)
    fig = px.bar(counts, x=x, y="Employees", title=title, text="Employees")
    fig.update_traces(marker_color=COLOR_PRIMARY, textposition="outside")
    fig.update_layout(xaxis_title=None)
    return style(fig, height)


# --------------------------------------------------------------------------- #
# 4. Dashboard sections
# --------------------------------------------------------------------------- #
def section_overview(df: pd.DataFrame) -> None:
    st.header("A. Workforce Overview")
    k = an.kpis(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Employees", f"{k['total_employees']:,}")
    c2.metric("Average Age", f"{k['average_age']:.1f} yrs")
    c3.metric("Average Monthly Salary", f"{CURRENCY} {k['average_income']:,.0f}")
    c4.metric("Overall Attrition Rate", f"{k['attrition_rate']:.1f}%")


def section_demographics(df: pd.DataFrame) -> None:
    st.header("B. Employee Demographics")
    c1, c2 = st.columns(2)

    gender = an.count_by(df, "Gender")
    fig = px.pie(gender, names="Gender", values="Employees", hole=0.5,
                 title="Employees by Gender",
                 color_discrete_sequence=[COLOR_PRIMARY, "#F2A541", "#7A7A7A"])
    c1.plotly_chart(style(fig))

    c2.plotly_chart(bar_count(df, "Age_Group", "Age Group Distribution", an.AGE_ORDER))

    dept = an.count_by(df, "Department").sort_values("Employees")
    fig = px.bar(dept, x="Employees", y="Department", orientation="h",
                 title="Employees by Department", text="Employees")
    fig.update_traces(marker_color=COLOR_PRIMARY, textposition="outside")
    fig.update_layout(yaxis_title=None)
    st.plotly_chart(style(fig, 340))


def section_attrition(df: pd.DataFrame) -> None:
    st.header("C. Attrition Analysis")
    c1, c2 = st.columns(2)
    c1.plotly_chart(bar_rate(df, "Department", "Attrition Rate by Department"))
    c2.plotly_chart(bar_rate(df, "Overtime", "Attrition Rate by Overtime"))

    tenure = an.rate_by(df, "Tenure_Group")
    fig = px.line(tenure, x="Tenure_Group", y="Attrition_Rate", markers=True,
                  hover_data=["Employees", "Leavers"],
                  title="Attrition Rate by Years at Company")
    fig.update_traces(line_color=COLOR_ALERT)
    fig.update_layout(xaxis_title="Years at company", yaxis_title="Attrition rate (%)")
    st.plotly_chart(style(fig))

    st.plotly_chart(bar_rate(df, "Job_Role", "Attrition Rate by Job Role",
                             horizontal=True, height=max(400, 30 * df["Job_Role"].nunique())))


def section_compensation(df: pd.DataFrame) -> None:
    st.header("D. Compensation Analysis")
    c1, c2 = st.columns(2)

    avg = an.avg_income_by(df, "Department").sort_values("Average_Income")
    fig = px.bar(avg, x="Average_Income", y="Department", orientation="h",
                 title=f"Average Monthly Salary by Department ({CURRENCY})",
                 text=avg["Average_Income"].map("{:,.0f}".format))
    fig.update_traces(marker_color=COLOR_PRIMARY, textposition="outside")
    fig.update_layout(yaxis_title=None, xaxis_title=None)
    c1.plotly_chart(style(fig))

    fig = px.histogram(df, x="Monthly_Income", nbins=30, color="Attrition",
                       color_discrete_map=COLOR_ATTRITION, barmode="overlay",
                       opacity=0.75, marginal="box",
                       title=f"Salary Distribution ({CURRENCY})")
    fig.update_layout(xaxis_title=f"Monthly income ({CURRENCY})", yaxis_title="Employees")
    c2.plotly_chart(style(fig))

    order = (df.groupby("Job_Role")["Monthly_Income"].median()
               .sort_values().index.tolist())
    fig = px.box(df, x="Monthly_Income", y="Job_Role", color_discrete_sequence=[COLOR_PRIMARY],
                 category_orders={"Job_Role": order},
                 title=f"Salary Comparison by Job Role ({CURRENCY})")
    fig.update_layout(xaxis_title=f"Monthly income ({CURRENCY})", yaxis_title=None)
    st.plotly_chart(style(fig, max(400, 30 * df["Job_Role"].nunique())))


def section_satisfaction(df: pd.DataFrame) -> None:
    st.header("E. Employee Satisfaction & Performance")
    c1, c2 = st.columns(2)

    sat = df.assign(Label=df["Job_Satisfaction"].map(an.SATISFACTION_LABELS))
    labels = list(an.SATISFACTION_LABELS.values())
    c1.plotly_chart(bar_count(sat, "Label", "Job Satisfaction Distribution", labels))

    perf = df.assign(Label=df["Performance_Rating"].map(an.PERFORMANCE_LABELS))
    c2.plotly_chart(bar_count(perf, "Label", "Performance Rating Distribution",
                              list(an.PERFORMANCE_LABELS.values())))

    c3, c4 = st.columns(2)

    # Work-life balance: headcount + attrition rate per score
    wlb = an.rate_by(df, "Work_Life_Balance").sort_values("Work_Life_Balance")
    wlb["Label"] = wlb["Work_Life_Balance"].map(an.WLB_LABELS)
    fig = go.Figure()
    fig.add_bar(x=wlb["Label"], y=wlb["Employees"], name="Employees",
                marker_color=COLOR_PRIMARY)
    fig.add_scatter(x=wlb["Label"], y=wlb["Attrition_Rate"], name="Attrition rate (%)",
                    yaxis="y2", mode="lines+markers", line=dict(color=COLOR_ALERT))
    fig.update_layout(title="Work-Life Balance: Headcount & Attrition Rate",
                      yaxis=dict(title="Employees"),
                      yaxis2=dict(title="Attrition rate (%)", overlaying="y", side="right"),
                      legend=dict(orientation="h", y=-0.15))
    c3.plotly_chart(style(fig))

    # Satisfaction vs attrition: job + environment satisfaction
    frames = []
    for col, name in [("Job_Satisfaction", "Job Satisfaction"),
                      ("Environment_Satisfaction", "Environment Satisfaction")]:
        r = an.satisfaction_vs_attrition(df, col).rename(columns={col: "Score"})
        r["Measure"] = name
        frames.append(r)
    comp = pd.concat(frames)
    comp["Score"] = comp["Score"].map(an.SATISFACTION_LABELS)
    fig = px.bar(comp, x="Score", y="Attrition_Rate", color="Measure", barmode="group",
                 category_orders={"Score": list(an.SATISFACTION_LABELS.values())},
                 color_discrete_sequence=[COLOR_ALERT, "#F2A541"],
                 hover_data=["Employees", "Leavers"],
                 title="Satisfaction vs Attrition Rate")
    fig.update_layout(xaxis_title="Satisfaction level", yaxis_title="Attrition rate (%)")
    c4.plotly_chart(style(fig))


# --------------------------------------------------------------------------- #
# 5. Main
# --------------------------------------------------------------------------- #
def main() -> None:
    st.title("👥 HR Workforce Analytics Dashboard")
    st.caption("Explore workforce demographics, attrition, compensation, satisfaction "
               "and performance. Use the sidebar to filter the data.")

    try:
        data = get_data()
    except FileNotFoundError:
        st.error("Cleaned dataset not found. Run `python generate_data.py` and "
                 "`python data_cleaning.py` first.")
        st.stop()

    filtered = apply_filters(data)
    if filtered.empty:
        st.warning("No employees match the selected filters. Adjust the sidebar filters.")
        st.stop()

    section_overview(filtered)
    st.divider()
    section_demographics(filtered)
    st.divider()
    section_attrition(filtered)
    st.divider()
    section_compensation(filtered)
    st.divider()
    section_satisfaction(filtered)

    with st.expander("📄 View filtered data"):
        st.dataframe(filtered.drop(columns=["Attrition_Flag"]), hide_index=True)
        st.download_button("Download filtered data (CSV)",
                           filtered.to_csv(index=False).encode("utf-8"),
                           "hr_filtered.csv", "text/csv")


main()
