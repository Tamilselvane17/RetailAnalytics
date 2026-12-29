from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Retail Big Data Analytics",
    page_icon="📊",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
RESULTS_PATH = BASE_DIR / "results.txt"
REPORTS_DIR = BASE_DIR / "reports"


@st.cache_data
def load_results(path: Path) -> pd.DataFrame:
    """Parse MapReduce key-value output from results.txt."""
    records = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            key, value = line.split("\t", 1)
            metric, name = key.split("|", 1)
            records.append((metric, name, int(value)))
    return pd.DataFrame(records, columns=["Metric", "Name", "Value"])


if not RESULTS_PATH.exists():
    st.error(f"Missing `{RESULTS_PATH.name}`. Run the MapReduce pipeline first.")
    st.stop()

df = load_results(RESULTS_PATH)


def get_metric(metric: str) -> pd.DataFrame:
    return df[df["Metric"] == metric].copy()


stores = get_metric("STORE")
products_qty = get_metric("PRODUCT")
products_rev = get_metric("PRODUCT_REVENUE")
categories = get_metric("CATEGORY")
hourly = get_metric("HOUR").sort_values("Name")
daily = get_metric("DAY").sort_values("Name")
totals = get_metric("TOTAL").set_index("Name")["Value"]

st.title("Retail Big Data Analytics Dashboard")
st.caption(
    "Use Case 1 — Apache Hadoop HDFS + Streaming MapReduce (Python) | 200 Stores, 100,000 POS Transactions"
)

# Sidebar controls
st.sidebar.header("Dashboard Controls")
top_n = st.sidebar.slider("Stores to display (Top / Bottom N)", 5, 25, 10)
alert_threshold = st.sidebar.slider("Daily sales-drop alert threshold (%)", 1, 25, 10)

total_revenue = int(totals.get("Revenue", 0))
total_txns = int(totals.get("Transactions", 0))
best_store = stores.nlargest(1, "Value").iloc[0]
worst_store = stores.nsmallest(1, "Value").iloc[0]
best_product = products_qty.nlargest(1, "Value").iloc[0]
peak_hour = hourly.nlargest(1, "Value").iloc[0]

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Transactions", f"{total_txns:,}")
col2.metric("Total Revenue", f"INR {total_revenue / 1e7:,.2f} Cr")
col3.metric("Highest Store", best_store["Name"], f"INR {best_store['Value']:,.0f}")
col4.metric("Lowest Store", worst_store["Name"], f"INR {worst_store['Value']:,.0f}")
col5.metric("Top Product", best_product["Name"], f"{best_product['Value']:,} units")

st.divider()

tab_stores, tab_products, tab_trends, tab_decisions = st.tabs(
    [
        "Store Performance",
        "Products & Categories",
        "Hourly & Daily Trends",
        "HDFS & Business Decisions",
    ]
)

with tab_stores:
    top_stores = stores.nlargest(top_n, "Value").sort_values("Value", ascending=False)
    bottom_stores = stores.nsmallest(top_n, "Value").sort_values("Value", ascending=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader(f"Top {top_n} Stores by Revenue (INR)")
        st.bar_chart(top_stores.set_index("Name")["Value"], color="#176B87")
        st.dataframe(
            top_stores[["Name", "Value"]].rename(columns={"Name": "Store ID", "Value": "Revenue (INR)"}),
            width="stretch",
            hide_index=True,
        )
    with c2:
        st.subheader(f"Bottom {top_n} Stores by Revenue (INR)")
        st.bar_chart(bottom_stores.set_index("Name")["Value"], color="#B85042")
        st.dataframe(
            bottom_stores[["Name", "Value"]].rename(columns={"Name": "Store ID", "Value": "Revenue (INR)"}),
            width="stretch",
            hide_index=True,
        )

with tab_products:
    top_products_qty = products_qty.nlargest(10, "Value")
    top_products_rev = products_rev.nlargest(10, "Value")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Top 10 Products by Units Sold")
        st.bar_chart(top_products_qty.set_index("Name")["Value"], color="#176B87")
    with c2:
        st.subheader("Top 10 Products by Revenue (INR)")
        st.bar_chart(top_products_rev.set_index("Name")["Value"], color="#2E8B57")

    st.subheader("Category-wise Revenue (INR)")
    cat_sorted = categories.sort_values("Value", ascending=False)
    cat_sorted["Share (%)"] = (cat_sorted["Value"] / total_revenue * 100).round(2)
    c3, c4 = st.columns([2, 1])
    with c3:
        st.bar_chart(cat_sorted.set_index("Name")["Value"], color="#176B87")
    with c4:
        st.dataframe(
            cat_sorted[["Name", "Value", "Share (%)"]].rename(
                columns={"Name": "Category", "Value": "Revenue (INR)"}
            ),
            width="stretch",
            hide_index=True,
        )

with tab_trends:
    daily["Change (%)"] = (daily["Value"].pct_change() * 100).round(2)
    alerts = daily[daily["Change (%)"] <= -alert_threshold]

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Revenue by Hour of Day")
        st.line_chart(hourly.set_index("Name")["Value"], color="#176B87")
        st.info(
            f"Peak sales hour: **{peak_hour['Name']}:00–{peak_hour['Name']}:59** "
            f"(INR {peak_hour['Value']:,.0f}). Simulated timestamps span all 24 hours."
        )
    with c2:
        st.subheader("Daily Sales Performance")
        st.line_chart(daily.set_index("Name")["Value"], color="#176B87")
        if alerts.empty:
            st.success(f"No daily sales drop of {alert_threshold}% or more detected.")
        else:
            for _, row in alerts.iterrows():
                st.warning(f"ALERT: {row['Name']} sales declined by {abs(row['Change (%)']):.2f}%")

    st.subheader("Daily Sales Breakdown")
    st.dataframe(
        daily[["Name", "Value", "Change (%)"]].rename(
            columns={"Name": "Date", "Value": "Revenue (INR)"}
        ),
        width="stretch",
        hide_index=True,
    )

with tab_decisions:
    st.subheader("Recommended Business Decisions")
    st.markdown(
        f"""
        1. **Close the Store Performance Gap (`{best_store['Name']}` vs `{worst_store['Name']}`):**
           `{best_store['Name']}` generated **INR {best_store['Value']:,.0f}** while `{worst_store['Name']}`
           generated **INR {worst_store['Value']:,.0f}**. Study `{best_store['Name']}`'s merchandising and
           promotions while auditing local demand and operations at `{worst_store['Name']}`.
        2. **Prioritize Electronics & High-Demand Stock Planning:**
           **Electronics** leads category revenue, and **{best_product['Name']}** leads unit volume
           (**{best_product['Value']:,} units**). Validate stock levels and replenishment schedules before
           increasing purchase orders.
        3. **Staffing & Campaign Alignment:**
           Apply the hourly MapReduce aggregation to live store opening hours to schedule peak-hour
           staffing and targeted promotions.
        """
    )

    st.subheader("Hadoop & HDFS Execution Summary")
    st.markdown(
        """
        - **Dataset:** `retail_sales.csv` (100,000 transactions, 6.2 MiB) generated via `generate_dataset.py` (`seed=42`).
        - **MapReduce:** Apache Hadoop Streaming (`hadoop-streaming-3.4.3.jar`) with `mapper.py` and `reducer.py` produced 278 aggregated keys from 800,000 intermediate records.
        - **HDFS Block Demo:** Uploaded with `dfs.blocksize=1048576` (1 MiB) → split into **7 healthy blocks** (6 × 1 MiB + 1 × 205,499 B) with replication factor `1`.
        """
    )

    if REPORTS_DIR.exists():
        with st.expander("View Pre-generated Matplotlib Lab Report Charts"):
            chart_files = sorted(REPORTS_DIR.glob("*.png"))
            for chart_path in chart_files:
                st.image(str(chart_path), caption=chart_path.name, width="stretch")
