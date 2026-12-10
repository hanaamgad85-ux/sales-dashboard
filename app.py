from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Egypt Retail Dashboard", layout="wide")


@st.cache_data
def load_data():
    return pd.read_csv(Path(__file__).parent / "sales.csv", parse_dates=["date"])


df = load_data()

st.title("Egypt Retail Sales Dashboard")
st.caption("Sample (synthetic) data, amounts in EGP")

# Filters (slice and dice)
st.sidebar.header("Filters")
first, last = df["date"].min().date(), df["date"].max().date()
dates = st.sidebar.date_input("Date range", (first, last), min_value=first, max_value=last)


def pick(label, column):
    options = sorted(df[column].unique())
    return st.sidebar.multiselect(label, options, default=options)


branches = pick("Branch", "branch")
categories = pick("Category", "category")
channels = pick("Channel", "channel")

# While a range is being picked, only the start date exists
start, end = dates if len(dates) == 2 else (dates[0], last)
data = df[
    df["date"].between(pd.Timestamp(start), pd.Timestamp(end))
    & df["branch"].isin(branches)
    & df["category"].isin(categories)
    & df["channel"].isin(channels)
]

if data.empty:
    st.warning("No data matches these filters. Select at least one option in each.")
    st.stop()

# KPI cards
sales, profit, orders = data["sales"].sum(), data["profit"].sum(), len(data)
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Sales (EGP)", f"{sales:,.0f}")
k2.metric("Profit (EGP)", f"{profit:,.0f}")
k3.metric("Profit margin", f"{profit / sales:.1%}")
k4.metric("Orders", f"{orders:,}")
k5.metric("Avg order (EGP)", f"{sales / orders:,.0f}")

# Automatic insight
by_branch = data.groupby("branch")[["sales", "profit"]].sum()
by_branch["margin"] = by_branch["profit"] / by_branch["sales"]
top = by_branch["sales"].idxmax()
message = f"{top} leads with {by_branch.loc[top, 'sales'] / sales:.0%} of sales."
if len(by_branch) > 1:
    low = by_branch["margin"].idxmin()
    message += f" {low} has the lowest profit margin ({by_branch.loc[low, 'margin']:.1%})."
st.info(message)

# Charts
monthly = data.groupby(data["date"].dt.to_period("M").dt.to_timestamp())[["sales", "profit"]].sum().reset_index()
st.plotly_chart(px.line(monthly, x="date", y=["sales", "profit"], markers=True, title="Monthly sales and profit"))

left, right = st.columns(2)
left.plotly_chart(px.bar(data.groupby(["branch", "channel"], as_index=False)["sales"].sum(),
                         x="branch", y="sales", color="channel", title="Sales by branch and channel"))
right.plotly_chart(px.pie(data.groupby("category", as_index=False)["sales"].sum(),
                          names="category", values="sales", hole=0.5, title="Sales by category"))

# Drill-down and download
st.subheader("Branch by category (sales)")
st.dataframe(data.pivot_table(index="branch", columns="category", values="sales", aggfunc="sum").round(0))
st.download_button("Download filtered data (CSV)", data.to_csv(index=False), "filtered_sales.csv", "text/csv")
