# Retail Big Data Analytics (Hadoop HDFS + MapReduce + Streamlit)

Use Case 1 implementation for retail point-of-sale analytics across 200 stores and 100,000 transactions.

## Files
- `generate_dataset.py` — Generates `retail_sales.csv` (100,000 synthetic transactions, seed `42`)
- `mapper.py` — Hadoop Streaming Mapper emitting store, product, category, hourly, daily, and total metrics
- `reducer.py` — Hadoop Streaming Reducer aggregating values per key
- `dashboard.py` — Batch BI script generating PNG charts and CSV reports in `reports/`
- `streamlit_app.py` — Interactive Streamlit BI dashboard powered by `results.txt`
- `results.txt` — Aggregated MapReduce output from Hadoop Streaming (`TOTAL|Revenue = 2497708920`, `TOTAL|Transactions = 100000`)

## Run Streamlit Locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```
