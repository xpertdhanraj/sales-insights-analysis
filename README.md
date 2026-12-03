# 📊 Sales Insights Analysis

A **data-analysis** project that cleans two years of e-commerce orders, computes business KPIs and creates an HTML report with charts and written insights.

![Report screenshot](docs/screenshot.png)

## 🔍 What it does
- **Data cleaning:** removes duplicate rows and invalid quantities, and labels missing regions
- **KPIs:** total revenue, orders, customers, average order value and year-over-year growth
- **Analysis:** monthly trend, category mix, top products, weekday patterns, regional and channel share
- **Automatic insights:** the bullet points in the report are calculated from the data, not hard-coded
- **Report:** `reports/report.html` with 5 charts

## 💡 Sample findings
- Revenue grew **~19% year over year**
- **November and December** bring in a large share of yearly revenue, so plan stock early
- **Weekends** earn noticeably more per day than weekdays

## 🛠 Tech Stack
`Python` · `pandas` · `NumPy` · `Matplotlib` · `pytest`

## 🚀 Run it locally
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python generate_data.py         # creates data/orders.csv (reproducible)
python analysis.py              # writes reports/report.html
pytest
```

> ℹ️ The dataset is **synthetic**. `generate_data.py` creates it with a fixed random seed and includes realistic seasonality, growth and deliberate data-quality problems to practise cleaning.

Want real data? Try [UCI – Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail).

**Author:** [Dhanraj Kumar](https://github.com/xpertdhanraj)
