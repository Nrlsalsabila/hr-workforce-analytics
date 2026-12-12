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
COLOR_PRIMARY = "#6C5CE7"   # violet
COLOR_ALERT = "#F43F5E"     # rose (attrition / risk)
COLOR_TEAL = "#14B8A6"
COLOR_AMBER = "#F59E0B"
COLOR_INK = "#1E1B4B"
COLOR_ATTRITION = {"Yes": COLOR_ALERT, "No": COLOR_PRIMARY}

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
        html, body, [class*="css"], .stApp {font-family: 'Plus Jakarta Sans', sans-serif;}

        /* ---------- page background ---------- */
        .stApp {
            background:
                radial-gradient(900px 500px at 100% -5%, rgba(108,92,231,.14), transparent 60%),
                radial-gradient(800px 500px at -5% 35%, rgba(20,184,166,.10), transparent 60%),
                radial-gradient(700px 400px at 95% 80%, rgba(244,63,94,.07), transparent 60%),
                #F5F6FC;
        }
        header[data-testid="stHeader"] {background: transparent;}
        .block-container {padding-top: 1.4rem; padding-bottom: 3rem; max-width: 1280px;}
        hr {border: none !important; height: 1px; margin: 1.6rem 0 !important;
            background: linear-gradient(90deg, transparent, rgba(108,92,231,.25), transparent) !important;}

        /* ---------- hero banner ---------- */
        .hero {
            background: linear-gradient(120deg, #1E1B4B 0%, #4338CA 55%, #14B8A6 130%);
            border-radius: 22px; padding: 30px 36px; margin-bottom: 1.6rem;
            box-shadow: 0 18px 40px rgba(67,56,202,.25); position: relative; overflow: hidden;
        }
        .hero::after {content: ""; position: absolute; right: -60px; top: -80px; width: 280px; height: 280px;
            border-radius: 50%; background: rgba(255,255,255,.08);}
        .hero h1 {color: #fff; font-size: 2.1rem; font-weight: 800; margin: 0; letter-spacing: -.02em;}
        .hero p {color: rgba(255,255,255,.78); margin: .5rem 0 0; font-size: 1rem; max-width: 640px;}

        /* ---------- section titles ---------- */
        .sec {border-left: 5px solid #6C5CE7; padding-left: 14px; margin: .2rem 0 1.1rem;}
        .sec h2 {color: #1E1B4B; font-size: 1.45rem; font-weight: 800; margin: 0; padding: 0;}
        .sec p {color: #6B7280; margin: .15rem 0 0; font-size: .92rem;}

        /* ---------- KPI cards ---------- */
        div[data-testid="stMetric"] {
            background: #fff; border-radius: 18px; padding: 18px 22px;
            border: 1px solid rgba(108,92,231,.12); border-top: 4px solid #6C5CE7;
            box-shadow: 0 8px 26px rgba(60,50,140,.08);
        }
        div[data-testid="column"]:nth-child(2) div[data-testid="stMetric"] {border-top-color: #14B8A6;}
        div[data-testid="column"]:nth-child(3) div[data-testid="stMetric"] {border-top-color: #F59E0B;}
        div[data-testid="column"]:nth-child(4) div[data-testid="stMetric"] {border-top-color: #F43F5E;}
        div[data-testid="stMetricLabel"] p {color: #6B7280; font-weight: 600; font-size: .9rem;}
        div[data-testid="stMetricValue"] {color: #1E1B4B; font-weight: 800;}

        /* ---------- chart cards ---------- */
        div[data-testid="stPlotlyChart"] {
            background: #fff; border-radius: 18px; padding: 10px 12px;
            border: 1px solid rgba(108,92,231,.10);
            box-shadow: 0 8px 26px rgba(60,50,140,.07);
        }

        /* ---------- sidebar ---------- */
        section[data-testid="stSidebar"] {
            background: linear-gradient(185deg, #1B1740 0%, #2A2270 60%, #3730A3 100%);
            border-right: none;
        }
        section[data-testid="stSidebar"] * {color: #E9E7FF;}
        section[data-testid="stSidebar"] label p {font-weight: 600; font-size: .92rem;}
        .side-brand {display: flex; align-items: center; gap: 12px; padding: 4px 0 6px;}
        .side-brand .logo {width: 44px; height: 44px; border-radius: 14px; font-size: 22px;
            display: flex; align-items: center; justify-content: center;
            background: linear-gradient(135deg, #6C5CE7, #14B8A6);}
        .side-brand b {font-size: 1.05rem; color: #fff; display: block; line-height: 1.2;}
        .side-brand span {font-size: .78rem; color: #B9B4F5;}
        .side-title {font-weight: 700; font-size: .95rem; margin: 1rem 0 .2rem; color: #fff;}
        section[data-testid="stSidebar"] hr {margin: 1rem 0 !important;
            background: rgba(255,255,255,.18) !important;}

        /* dropdown boxes */
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
            background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.2);
            border-radius: 12px;
        }
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div:hover,
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div:focus-within {
            border-color: #14B8A6;
        }
        /* selected tags */
        section[data-testid="stSidebar"] span[data-baseweb="tag"] {
            background: linear-gradient(135deg, #6C5CE7, #8B7CF6); border-radius: 8px;
            color: #fff;
        }
        section[data-testid="stSidebar"] span[data-baseweb="tag"] * {color: #fff;}

        /* attrition radio -> pill buttons */
        section[data-testid="stSidebar"] div[role="radiogroup"] {gap: 8px;}
        section[data-testid="stSidebar"] div[role="radiogroup"] label {
            background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.15);
            border-radius: 12px; padding: 8px 14px; width: 100%; transition: all .15s;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
            background: rgba(255,255,255,.14);
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(135deg, #6C5CE7, #14B8A6); border-color: transparent;
        }

        /* count badge */
        .count-badge {background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.18);
            border-radius: 14px; padding: 12px 14px; margin-top: .4rem;}
        .count-badge b {font-size: 1.5rem; color: #fff;}
        .count-badge span {display: block; font-size: .8rem; color: #B9B4F5;}

        /* expander + buttons */
        div[data-testid="stExpander"] {background: #fff; border-radius: 16px;
            border: 1px solid rgba(108,92,231,.12); box-shadow: 0 8px 26px rgba(60,50,140,.06);}
        div.stDownloadButton button {background: linear-gradient(135deg, #6C5CE7, #14B8A6);
            color: #fff; border: none; border-radius: 12px; font-weight: 600;}
        div.stDownloadButton button:hover {filter: brightness(1.08); color: #fff;}
    </style>
    """,
    unsafe_allow_html=True,
)


def section_title(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="sec"><h2>{title}</h2><p>{subtitle}</p></div>',
                unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# 2. Data loading and filters
# --------------------------------------------------------------------------- #
@st.cache_data
def get_data() -> pd.DataFrame:
    return an.load_data()


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar filters and return the filtered dataframe."""
    st.sidebar.markdown(
        '<div class="side-brand"><div class="logo">👥</div>'
        '<div><b>HR Analytics</b><span>Workforce dashboard</span></div></div>',
        unsafe_allow_html=True)
    st.sidebar.markdown("---")
    st.sidebar.markdown('<div class="side-title">🔎 Filter employees</div>',
                        unsafe_allow_html=True)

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
    st.sidebar.markdown(
        f'<div class="count-badge"><b>{mask.sum():,}</b>'
        f'<span>of {len(df):,} employees shown</span></div>',
        unsafe_allow_html=True)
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
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=55, b=10),
                      title_font_size=16, title_font_color=COLOR_INK,
                      legend_title_text="", paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Plus Jakarta Sans, sans-serif", color="#4B5563"),
                      hoverlabel=dict(bgcolor=COLOR_INK, font_color="white"))
    fig.update_xaxes(showgrid=False, linecolor="#E5E7EB")
    fig.update_yaxes(gridcolor="#EEF0F6", zeroline=False)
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
    section_title("Workforce Overview", "Headline numbers for the current selection")
    k = an.kpis(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Employees", f"{k['total_employees']:,}")
    c2.metric("Average Age", f"{k['average_age']:.1f} yrs")
    c3.metric("Average Monthly Salary", f"{CURRENCY} {k['average_income']:,.0f}")
    c4.metric("Overall Attrition Rate", f"{k['attrition_rate']:.1f}%")


def section_demographics(df: pd.DataFrame) -> None:
    section_title("Employee Demographics", "Who works here: gender, age and department")
    c1, c2 = st.columns(2)

    gender = an.count_by(df, "Gender")
    fig = px.pie(gender, names="Gender", values="Employees", hole=0.5,
                 title="Employees by Gender",
                 color_discrete_sequence=[COLOR_PRIMARY, COLOR_TEAL, COLOR_AMBER])
    c1.plotly_chart(style(fig))

    c2.plotly_chart(bar_count(df, "Age_Group", "Age Group Distribution", an.AGE_ORDER))

    dept = an.count_by(df, "Department").sort_values("Employees")
    fig = px.bar(dept, x="Employees", y="Department", orientation="h",
                 title="Employees by Department", text="Employees")
    fig.update_traces(marker_color=COLOR_PRIMARY, textposition="outside")
    fig.update_layout(yaxis_title=None)
    st.plotly_chart(style(fig, 340))


def section_attrition(df: pd.DataFrame) -> None:
    section_title("Attrition Analysis", "Where and why people leave")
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
    section_title("Compensation Analysis", "Monthly salary across departments and roles")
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
    section_title("Satisfaction & Performance", "How people feel, and how that links to attrition")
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
    fig = style(fig)
    fig.update_yaxes(showgrid=False, selector=dict(overlaying="y"))
    c3.plotly_chart(fig)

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
                 color_discrete_sequence=[COLOR_ALERT, COLOR_AMBER],
                 hover_data=["Employees", "Leavers"],
                 title="Satisfaction vs Attrition Rate")
    fig.update_layout(xaxis_title="Satisfaction level", yaxis_title="Attrition rate (%)")
    c4.plotly_chart(style(fig))


# --------------------------------------------------------------------------- #
# 5. Main
# --------------------------------------------------------------------------- #
def main() -> None:
    st.markdown(
        '<div class="hero"><h1>HR Workforce Analytics</h1>'
        '<p>Explore demographics, attrition, compensation, satisfaction and performance. '
        'Use the filters on the left to focus on any team or role.</p></div>',
        unsafe_allow_html=True)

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
