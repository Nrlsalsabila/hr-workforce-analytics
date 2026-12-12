"""
app.py
------
Interactive HR Workforce Analytics Dashboard (Streamlit + Plotly).

Run:  streamlit run app.py

Layout
  * Header banner + KPI cards (always visible, react to filters)
  * Tabs: Demographics | Attrition | Compensation | Satisfaction & Performance | Data
  * Sidebar filters with a Reset button

All KPIs and charts are calculated dynamically from the cleaned dataset using
the functions in analysis.py.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analysis as an

# --------------------------------------------------------------------------- #
# 1. Page setup, theme and constants
# --------------------------------------------------------------------------- #
st.set_page_config(page_title="HR Workforce Analytics", page_icon="👥", layout="wide")

CURRENCY = "RM"  # change to "$" etc. if you prefer
COLOR_PRIMARY = "#3B82C4"
COLOR_ALERT = "#E4572E"
COLOR_ACCENT = "#F2A541"
COLOR_ATTRITION = {"Yes": COLOR_ALERT, "No": COLOR_PRIMARY}

st.markdown(
    """
    <style>
        .block-container {padding-top: 1.2rem; padding-bottom: 2rem;}

        /* Header banner */
        .hero {
            background: linear-gradient(120deg, #1E3A5F 0%, #3B82C4 100%);
            padding: 22px 28px; border-radius: 14px; margin-bottom: 18px;
        }
        .hero h1 {color: #fff; margin: 0; font-size: 1.8rem; font-weight: 700;}
        .hero p  {color: #DCE9F7; margin: 4px 0 0 0; font-size: 0.95rem;}

        /* KPI cards */
        div[data-testid="stMetric"] {
            background: rgba(59, 130, 196, 0.08);
            border: 1px solid rgba(59, 130, 196, 0.25);
            border-left: 5px solid #3B82C4;
            padding: 14px 18px; border-radius: 12px;
        }
        div[data-testid="stMetricValue"] {font-size: 1.9rem; font-weight: 700;}
        div[data-testid="stMetricLabel"] p {font-size: 0.9rem; opacity: 0.8;}

        /* Tabs */
        button[data-baseweb="tab"] {font-size: 1rem; font-weight: 600; padding: 10px 18px;}

        /* Sidebar */
        section[data-testid="stSidebar"] h2 {font-size: 1.2rem;}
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


def _reset_filters(departments, genders, roles) -> None:
    """Callback for the Reset button: restore every filter to its default."""
    st.session_state["f_dept"] = list(departments)
    st.session_state["f_gender"] = list(genders)
    st.session_state["f_role"] = list(roles)
    st.session_state["f_attr"] = "All"
    st.session_state["prev_dept"] = list(departments)


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar filters and return the filtered dataframe."""
    all_depts = sorted(df["Department"].unique())
    all_genders = sorted(df["Gender"].unique())
    all_roles = sorted(df["Job_Role"].unique())

    # First run: everything selected
    st.session_state.setdefault("f_dept", all_depts)
    st.session_state.setdefault("f_gender", all_genders)
    st.session_state.setdefault("f_role", all_roles)
    st.session_state.setdefault("f_attr", "All")
    st.session_state.setdefault("prev_dept", all_depts)

    st.sidebar.header("🔎 Filters")
    st.sidebar.button("↺ Reset filters", use_container_width=True,
                      on_click=_reset_filters, args=(all_depts, all_genders, all_roles))

    st.sidebar.multiselect("Department", all_depts, key="f_dept")
    st.sidebar.multiselect("Gender", all_genders, key="f_gender")

    # Job roles depend on the selected departments.
    role_options = sorted(df.loc[df["Department"].isin(st.session_state["f_dept"]),
                                 "Job_Role"].unique())
    if st.session_state["f_dept"] != st.session_state["prev_dept"]:
        st.session_state["f_role"] = role_options          # dept changed -> select all roles
        st.session_state["prev_dept"] = list(st.session_state["f_dept"])
    else:                                                  # keep only valid choices
        st.session_state["f_role"] = [r for r in st.session_state["f_role"]
                                      if r in role_options]
    st.sidebar.multiselect("Job Role", role_options, key="f_role")

    st.sidebar.radio("Attrition", ["All", "Left", "Stayed"], key="f_attr", horizontal=True)

    mask = (df["Department"].isin(st.session_state["f_dept"])
            & df["Gender"].isin(st.session_state["f_gender"])
            & df["Job_Role"].isin(st.session_state["f_role"]))
    if st.session_state["f_attr"] == "Left":
        mask &= df["Attrition"] == "Yes"
    elif st.session_state["f_attr"] == "Stayed":
        mask &= df["Attrition"] == "No"

    st.sidebar.divider()
    st.sidebar.markdown(f"**{mask.sum():,}** of {len(df):,} employees selected")
    if st.session_state["f_attr"] != "All":
        st.sidebar.caption("Filtering on Attrition makes the attrition rate "
                           "100% or 0% by definition.")
    st.sidebar.caption("Data is synthetic and generated for portfolio use.")
    return df[mask]


# --------------------------------------------------------------------------- #
# 3. Chart helpers
# --------------------------------------------------------------------------- #
def style(fig: go.Figure, height: int = 360) -> go.Figure:
    """Apply a consistent look to every figure."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=55, b=10),
                      title_font_size=16, legend_title_text="",
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.2)")
    return fig


def bar_rate(data: pd.DataFrame, x: str, title: str, horizontal: bool = False,
             height: int = 360) -> go.Figure:
    """Bar chart of attrition rate (%) for each category in column x."""
    rate = an.rate_by(data, x)
    if horizontal:
        rate = rate.sort_values("Attrition_Rate")
        fig = px.bar(rate, x="Attrition_Rate", y=x, orientation="h",
                     hover_data=["Employees", "Leavers"], title=title)
        fig.update_traces(texttemplate="%{x:.1f}%", textposition="outside")
        fig.update_layout(xaxis_title="Attrition rate (%)", yaxis_title=None)
    else:
        fig = px.bar(rate, x=x, y="Attrition_Rate",
                     hover_data=["Employees", "Leavers"], title=title)
        fig.update_traces(texttemplate="%{y:.1f}%", textposition="outside")
        fig.update_layout(xaxis_title=None, yaxis_title="Attrition rate (%)")
    fig.update_traces(marker_color=COLOR_ALERT)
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
    """A. KPI cards (always visible above the tabs)."""
    k = an.kpis(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Employees", f"{k['total_employees']:,}")
    c2.metric("Average Age", f"{k['average_age']:.1f} yrs")
    c3.metric("Average Monthly Salary", f"{CURRENCY} {k['average_income']:,.0f}")
    c4.metric("Overall Attrition Rate", f"{k['attrition_rate']:.1f}%")


def tab_demographics(df: pd.DataFrame) -> None:
    c1, c2 = st.columns(2)

    gender = an.count_by(df, "Gender")
    fig = px.pie(gender, names="Gender", values="Employees", hole=0.5,
                 title="Employees by Gender",
                 color_discrete_sequence=[COLOR_PRIMARY, COLOR_ACCENT, "#7A7A7A"])
    c1.plotly_chart(style(fig))
    c2.plotly_chart(bar_count(df, "Age_Group", "Age Group Distribution", an.AGE_ORDER))

    dept = an.count_by(df, "Department").sort_values("Employees")
    fig = px.bar(dept, x="Employees", y="Department", orientation="h",
                 title="Employees by Department", text="Employees")
    fig.update_traces(marker_color=COLOR_PRIMARY, textposition="outside")
    fig.update_layout(yaxis_title=None)
    st.plotly_chart(style(fig, 340))


def tab_attrition(df: pd.DataFrame) -> None:
    c1, c2 = st.columns(2)
    c1.plotly_chart(bar_rate(df, "Department", "Attrition Rate by Department"))
    c2.plotly_chart(bar_rate(df, "Overtime", "Attrition Rate by Overtime"))

    tenure = an.rate_by(df, "Tenure_Group")
    fig = px.line(tenure, x="Tenure_Group", y="Attrition_Rate", markers=True,
                  hover_data=["Employees", "Leavers"],
                  title="Attrition Rate by Years at Company")
    fig.update_traces(line_color=COLOR_ALERT, line_width=3)
    fig.update_layout(xaxis_title="Years at company", yaxis_title="Attrition rate (%)")
    st.plotly_chart(style(fig))

    st.plotly_chart(bar_rate(df, "Job_Role", "Attrition Rate by Job Role",
                             horizontal=True, height=max(400, 30 * df["Job_Role"].nunique())))


def tab_compensation(df: pd.DataFrame) -> None:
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


def tab_satisfaction(df: pd.DataFrame) -> None:
    c1, c2 = st.columns(2)

    sat = df.assign(Label=df["Job_Satisfaction"].map(an.SATISFACTION_LABELS))
    c1.plotly_chart(bar_count(sat, "Label", "Job Satisfaction Distribution",
                              list(an.SATISFACTION_LABELS.values())))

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
                    yaxis="y2", mode="lines+markers", line=dict(color=COLOR_ALERT, width=3))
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
                 color_discrete_sequence=[COLOR_ALERT, COLOR_ACCENT],
                 hover_data=["Employees", "Leavers"],
                 title="Satisfaction vs Attrition Rate")
    fig.update_layout(xaxis_title="Satisfaction level", yaxis_title="Attrition rate (%)")
    c4.plotly_chart(style(fig))


def tab_data(df: pd.DataFrame) -> None:
    st.caption(f"{len(df):,} rows match the current filters.")
    st.dataframe(df.drop(columns=["Attrition_Flag"]), hide_index=True)
    st.download_button("⬇ Download filtered data (CSV)",
                       df.to_csv(index=False).encode("utf-8"),
                       "hr_filtered.csv", "text/csv")


# --------------------------------------------------------------------------- #
# 5. Main
# --------------------------------------------------------------------------- #
def main() -> None:
    st.markdown(
        """
        <div class="hero">
            <h1>👥 HR Workforce Analytics Dashboard</h1>
            <p>Explore demographics, attrition, compensation, satisfaction and
               performance. Use the sidebar to filter the data.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        data = get_data()
    except FileNotFoundError:
        st.error("Cleaned dataset not found. Make sure `hr_workforce_cleaned.csv` is in "
                 "the repo (in a `data/` folder or next to `app.py`), or run "
                 "`python generate_data.py` and `python data_cleaning.py` locally.")
        st.stop()

    filtered = apply_filters(data)
    if filtered.empty:
        st.warning("No employees match the selected filters. "
                   "Adjust the sidebar filters or press **Reset filters**.")
        st.stop()

    section_overview(filtered)
    st.write("")

    tabs = st.tabs(["👤 Demographics", "📉 Attrition", "💰 Compensation",
                    "😊 Satisfaction & Performance", "🗂 Data"])
    with tabs[0]:
        tab_demographics(filtered)
    with tabs[1]:
        tab_attrition(filtered)
    with tabs[2]:
        tab_compensation(filtered)
    with tabs[3]:
        tab_satisfaction(filtered)
    with tabs[4]:
        tab_data(filtered)


main()
