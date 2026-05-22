import io
from datetime import datetime
from typing import List

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Public Debt Calculator",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

REQUIRED_COLUMNS = [
    "Year",
    "Total Public Debt",
    "GDP",
    "Interest Payments",
    "Revenue Receipts",
]

SAMPLE_ROWS = [
    {"Year": 2020, "Total Public Debt": 8800000, "GDP": 19800000, "Interest Payments": 650000, "Revenue Receipts": 1650000},
    {"Year": 2021, "Total Public Debt": 9700000, "GDP": 20500000, "Interest Payments": 710000, "Revenue Receipts": 1740000},
    {"Year": 2022, "Total Public Debt": 10800000, "GDP": 23600000, "Interest Payments": 805000, "Revenue Receipts": 2100000},
    {"Year": 2023, "Total Public Debt": 11900000, "GDP": 27200000, "Interest Payments": 925000, "Revenue Receipts": 2380000},
    {"Year": 2024, "Total Public Debt": 13200000, "GDP": 29600000, "Interest Payments": 1050000, "Revenue Receipts": 2650000},
]


def clean_number(value):
    if pd.isna(value):
        return 0.0
    if isinstance(value, str):
        value = value.replace(",", "").strip()
        if value == "":
            return 0.0
    return float(value)


def validate_input(df: pd.DataFrame) -> List[str]:
    issues = []
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            issues.append(f"Missing required column: {col}")
    if issues:
        return issues

    for col in REQUIRED_COLUMNS:
        if df[col].isna().any():
            issues.append(f"Column '{col}' has blank values. Blank values are treated as zero only after correction.")

    numeric_cols = ["Total Public Debt", "GDP", "Interest Payments", "Revenue Receipts"]
    for col in numeric_cols:
        try:
            pd.to_numeric(df[col].astype(str).str.replace(",", ""), errors="raise")
        except Exception:
            issues.append(f"Column '{col}' contains non-numeric values.")

    if "Year" in df.columns:
        try:
            years = pd.to_numeric(df["Year"], errors="raise")
            if years.duplicated().any():
                issues.append("Duplicate years found. Keep one row per year for clean analysis.")
        except Exception:
            issues.append("Year column must contain valid years such as 2020, 2021, 2022.")

    return issues


def prepare_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = df[REQUIRED_COLUMNS]
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")

    for col in ["Total Public Debt", "GDP", "Interest Payments", "Revenue Receipts"]:
        df[col] = df[col].apply(clean_number)

    df = df.dropna(subset=["Year"])
    df = df.sort_values("Year").reset_index(drop=True)

    df["Debt to GDP (%)"] = (df["Total Public Debt"] / df["GDP"]).replace([float("inf"), -float("inf")], 0) * 100
    df["Interest to GDP (%)"] = (df["Interest Payments"] / df["GDP"]).replace([float("inf"), -float("inf")], 0) * 100
    df["Interest to Revenue Receipts (%)"] = (df["Interest Payments"] / df["Revenue Receipts"]).replace([float("inf"), -float("inf")], 0) * 100
    df["Debt Growth (%)"] = df["Total Public Debt"].pct_change() * 100
    df["GDP Growth (%)"] = df["GDP"].pct_change() * 100
    df["Interest Payment Growth (%)"] = df["Interest Payments"].pct_change() * 100

    def risk_category(row):
        debt_gdp = row["Debt to GDP (%)"]
        interest_rev = row["Interest to Revenue Receipts (%)"]
        if debt_gdp >= 80 or interest_rev >= 35:
            return "High fiscal pressure"
        if debt_gdp >= 60 or interest_rev >= 25:
            return "Moderate fiscal pressure"
        return "Comfortable / manageable"

    df["Risk Category"] = df.apply(risk_category, axis=1)
    return df


def generate_policy_note(df: pd.DataFrame, unit_label: str) -> str:
    latest = df.iloc[-1]
    first = df.iloc[0]
    debt_change = latest["Debt to GDP (%)"] - first["Debt to GDP (%)"]
    interest_rev = latest["Interest to Revenue Receipts (%)"]
    risk = latest["Risk Category"]

    if latest["Debt to GDP (%)"] >= 80:
        debt_comment = "The debt-to-GDP ratio is high and requires careful fiscal consolidation, prioritization of productive expenditure, and monitoring of contingent liabilities."
    elif latest["Debt to GDP (%)"] >= 60:
        debt_comment = "The debt-to-GDP ratio is in a moderate-risk zone and should be monitored along with revenue growth and interest costs."
    else:
        debt_comment = "The debt-to-GDP ratio is currently within a relatively manageable range, subject to continued growth and revenue performance."

    if interest_rev >= 35:
        interest_comment = "Interest payments are consuming a large share of revenue receipts, reducing fiscal space for welfare, infrastructure, and development expenditure."
    elif interest_rev >= 25:
        interest_comment = "Interest payments are material and may constrain discretionary expenditure if revenue growth weakens."
    else:
        interest_comment = "Interest payments appear manageable relative to revenue receipts, though trend monitoring is still necessary."

    note = f"""
Administrative Interpretation

Period covered: {int(first['Year'])} to {int(latest['Year'])}
Monetary unit used: {unit_label}

Latest position:
- Total public debt: {latest['Total Public Debt']:,.2f}
- GDP: {latest['GDP']:,.2f}
- Interest payments: {latest['Interest Payments']:,.2f}
- Revenue receipts: {latest['Revenue Receipts']:,.2f}
- Debt-to-GDP ratio: {latest['Debt to GDP (%)']:.2f}%
- Interest payments as share of revenue receipts: {latest['Interest to Revenue Receipts (%)']:.2f}%
- Fiscal pressure category: {risk}

Assessment:
The debt-to-GDP ratio changed by {debt_change:.2f} percentage points over the period. {debt_comment}
{interest_comment}

Administrative concerns:
1. Whether debt is increasing faster than GDP.
2. Whether interest payments are reducing fiscal flexibility.
3. Whether borrowing is supporting capital formation or routine revenue expenditure.
4. Whether future repayment and refinancing risks are being monitored.

Suggested administrative action:
- Track debt-to-GDP and interest-to-revenue ratios every year.
- Separate productive capital borrowing from borrowing used for routine expenditure.
- Monitor guarantees and off-budget liabilities where data is available.
- Link borrowing decisions to medium-term fiscal planning.
- Use this analysis with budget, deficit, and expenditure quality data before making conclusions.

Limitations:
This calculator uses user-entered summary values. It does not independently verify debt definitions, off-budget borrowings, guarantees, or classification differences across governments.
"""
    return note.strip()


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def df_to_excel_bytes(df: pd.DataFrame) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Public Debt Analysis")
    return output.getvalue()


st.title("🏛️ Public Debt Calculator")
st.caption("Offline-first public finance project: manually enter data, calculate fiscal ratios, and generate an administrative interpretation.")

with st.sidebar:
    st.header("Input Mode")
    input_mode = st.radio(
        "Choose how to enter data",
        ["Manual entry", "Upload CSV/Excel", "Use sample data"],
        index=0,
    )
    unit_label = st.selectbox(
        "Money unit used",
        ["₹ crore", "₹ lakh crore", "₹ million", "₹ billion", "Other / same unit throughout"],
        index=0,
    )
    st.info("Use the same unit for debt, GDP, interest payments, and revenue receipts.")

if input_mode == "Manual entry":
    st.subheader("Manual Data Entry")
    st.write("Enter one row per year. You may add, delete, or edit rows directly in the table.")
    raw_df = st.data_editor(
        pd.DataFrame(SAMPLE_ROWS),
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Year": st.column_config.NumberColumn("Year", min_value=1900, max_value=2100, step=1),
            "Total Public Debt": st.column_config.NumberColumn("Total Public Debt", min_value=0.0, step=1000.0),
            "GDP": st.column_config.NumberColumn("GDP", min_value=0.0, step=1000.0),
            "Interest Payments": st.column_config.NumberColumn("Interest Payments", min_value=0.0, step=1000.0),
            "Revenue Receipts": st.column_config.NumberColumn("Revenue Receipts", min_value=0.0, step=1000.0),
        },
    )
elif input_mode == "Upload CSV/Excel":
    st.subheader("Upload CSV or Excel")
    st.write("The uploaded file must contain these columns: Year, Total Public Debt, GDP, Interest Payments, Revenue Receipts.")
    uploaded_file = st.file_uploader("Upload file", type=["csv", "xlsx", "xls"])
    if uploaded_file is None:
        st.warning("Upload a CSV or Excel file to continue. You can use the sample file format from README.md.")
        st.stop()
    if uploaded_file.name.lower().endswith(".csv"):
        raw_df = pd.read_csv(uploaded_file)
    else:
        raw_df = pd.read_excel(uploaded_file)
else:
    st.subheader("Sample Data")
    raw_df = pd.DataFrame(SAMPLE_ROWS)
    st.dataframe(raw_df, use_container_width=True)

issues = validate_input(raw_df)
if issues:
    st.error("Please correct the following input issues:")
    for issue in issues:
        st.write(f"- {issue}")
    st.stop()

analysis_df = prepare_dataframe(raw_df)
if analysis_df.empty:
    st.error("No valid rows available for analysis.")
    st.stop()

latest = analysis_df.iloc[-1]

st.divider()
st.subheader("Key Fiscal Indicators")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Latest Debt-to-GDP", f"{latest['Debt to GDP (%)']:.2f}%")
col2.metric("Interest / Revenue", f"{latest['Interest to Revenue Receipts (%)']:.2f}%")
col3.metric("Interest / GDP", f"{latest['Interest to GDP (%)']:.2f}%")
col4.metric("Risk Category", latest["Risk Category"])

st.subheader("Trend Charts")
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=analysis_df["Year"], y=analysis_df["Debt to GDP (%)"], mode="lines+markers", name="Debt-to-GDP"))
    fig1.add_hline(y=60, line_dash="dash", annotation_text="60% watch level")
    fig1.add_hline(y=80, line_dash="dot", annotation_text="80% high pressure level")
    fig1.update_layout(title="Debt-to-GDP Ratio", xaxis_title="Year", yaxis_title="% of GDP")
    st.plotly_chart(fig1, use_container_width=True)

with chart_col2:
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=analysis_df["Year"], y=analysis_df["Interest to Revenue Receipts (%)"], mode="lines+markers", name="Interest / Revenue"))
    fig2.add_hline(y=25, line_dash="dash", annotation_text="25% watch level")
    fig2.add_hline(y=35, line_dash="dot", annotation_text="35% high pressure level")
    fig2.update_layout(title="Interest Burden on Revenue", xaxis_title="Year", yaxis_title="% of Revenue Receipts")
    st.plotly_chart(fig2, use_container_width=True)

chart_col3, chart_col4 = st.columns(2)
with chart_col3:
    fig3 = px.bar(
        analysis_df,
        x="Year",
        y=["Total Public Debt", "GDP"],
        barmode="group",
        title=f"Debt and GDP Comparison ({unit_label})",
    )
    st.plotly_chart(fig3, use_container_width=True)

with chart_col4:
    fig4 = px.line(
        analysis_df,
        x="Year",
        y=["Debt Growth (%)", "GDP Growth (%)", "Interest Payment Growth (%)"],
        markers=True,
        title="Growth Rates",
    )
    st.plotly_chart(fig4, use_container_width=True)

st.subheader("Analysis Table")
format_cols = [
    "Total Public Debt",
    "GDP",
    "Interest Payments",
    "Revenue Receipts",
    "Debt to GDP (%)",
    "Interest to GDP (%)",
    "Interest to Revenue Receipts (%)",
    "Debt Growth (%)",
    "GDP Growth (%)",
    "Interest Payment Growth (%)",
]
st.dataframe(analysis_df.style.format({col: "{:,.2f}" for col in format_cols}), use_container_width=True)

st.subheader("Administrative Interpretation")
policy_note = generate_policy_note(analysis_df, unit_label)
st.text_area("Generated note", policy_note, height=380)

st.subheader("Download Outputs")
d1, d2, d3 = st.columns(3)
with d1:
    st.download_button(
        "Download analysis CSV",
        data=df_to_csv_bytes(analysis_df),
        file_name="public_debt_analysis.csv",
        mime="text/csv",
    )
with d2:
    st.download_button(
        "Download analysis Excel",
        data=df_to_excel_bytes(analysis_df),
        file_name="public_debt_analysis.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
with d3:
    st.download_button(
        "Download policy note",
        data=policy_note.encode("utf-8"),
        file_name="public_debt_policy_note.txt",
        mime="text/plain",
    )

with st.expander("How to interpret the ratios"):
    st.markdown(
        """
        **Debt-to-GDP ratio** shows the size of public debt relative to the economy. A rising ratio means debt is growing faster than GDP.

        **Interest payments as % of revenue receipts** shows how much of the government's revenue is consumed by interest obligations. A high value reduces fiscal space for welfare, infrastructure, and development expenditure.

        **Interest payments as % of GDP** shows the macroeconomic burden of debt servicing.

        The risk thresholds in this project are educational and adjustable. They should not be treated as official legal thresholds.
        """
    )

st.caption(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')} | Offline-first educational tool for public finance analytics.")
