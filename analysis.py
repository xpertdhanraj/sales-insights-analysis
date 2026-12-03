"""Sales Insights: clean the orders data, compute KPIs, plot charts and write a report."""
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "orders.csv")
REPORTS = os.path.join(HERE, "reports")
FIGS = os.path.join(REPORTS, "figures")
PALETTE = ["#2563eb", "#f97316", "#16a34a", "#a855f7", "#e11d48"]
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.3, "font.size": 10})


def clean(df):
    """Remove duplicates and invalid rows, fix types and add a revenue column."""
    report = {"raw_rows": len(df)}
    df = df.drop_duplicates()
    report["duplicates_removed"] = report["raw_rows"] - len(df)
    invalid = df["quantity"] <= 0
    report["invalid_quantity_removed"] = int(invalid.sum())
    df = df[~invalid].copy()
    report["missing_region_filled"] = int(df["region"].isna().sum())
    df["region"] = df["region"].fillna("Unknown")
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["revenue"] = (df["unit_price"] * df["quantity"] * (1 - df["discount"])).round(2)
    df["month"] = df["order_date"].dt.to_period("M")
    df["weekday"] = df["order_date"].dt.day_name()
    report["clean_rows"] = len(df)
    return df, report


def kpis(df):
    years = sorted(df["order_date"].dt.year.unique())
    by_year = df.groupby(df["order_date"].dt.year)["revenue"].sum()
    yoy = (by_year.iloc[-1] / by_year.iloc[-2] - 1) * 100 if len(years) > 1 else None
    return {
        "total_revenue": round(float(df["revenue"].sum()), 2),
        "orders": int(df["order_id"].nunique()),
        "customers": int(df["customer_id"].nunique()),
        "avg_order_value": round(float(df["revenue"].sum() / df["order_id"].nunique()), 2),
        "yoy_growth_pct": round(float(yoy), 1) if yoy is not None else None,
        "discount_share_pct": round(float((df["discount"] > 0).mean() * 100), 1),
    }


def monthly_revenue(df):
    return df.groupby("month")["revenue"].sum()


def top_products(df, n=5):
    return df.groupby("product")["revenue"].sum().sort_values(ascending=False).head(n)


def share(df, column):
    s = df.groupby(column)["revenue"].sum().sort_values(ascending=False)
    return (s / s.sum() * 100).round(1)


def weekday_avg(df):
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    daily = df.groupby(["order_date", "weekday"])["revenue"].sum().reset_index()
    return daily.groupby("weekday")["revenue"].mean().reindex(order)


def save(fig, name):
    path = os.path.join(FIGS, name)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return f"figures/{name}"


def make_charts(df):
    os.makedirs(FIGS, exist_ok=True)
    charts = {}

    m = monthly_revenue(df)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(m.index.to_timestamp(), m.values / 1000, marker="o", color=PALETTE[0], lw=2)
    ax.fill_between(m.index.to_timestamp(), m.values / 1000, alpha=0.1, color=PALETTE[0])
    ax.set_title("Monthly revenue ($K)", loc="left", fontweight="bold")
    charts["monthly"] = save(fig, "monthly_revenue.png")

    cat = df.groupby(["month", "category"])["revenue"].sum().unstack().fillna(0)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.stackplot(cat.index.to_timestamp(), (cat / 1000).T.values, labels=cat.columns, colors=PALETTE, alpha=0.85)
    ax.legend(loc="upper left", fontsize=8, ncol=5, frameon=False)
    ax.set_title("Revenue by category ($K)", loc="left", fontweight="bold")
    charts["category"] = save(fig, "category_trend.png")

    tp = top_products(df, 8).sort_values()
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.barh(tp.index, tp.values / 1000, color=PALETTE[1])
    ax.set_title("Top products by revenue ($K)", loc="left", fontweight="bold")
    charts["products"] = save(fig, "top_products.png")

    wd = weekday_avg(df)
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.bar([d[:3] for d in wd.index], wd.values, color=[PALETTE[2] if d in ("Saturday", "Sunday") else "#94a3b8" for d in wd.index])
    ax.set_title("Average daily revenue by weekday ($)", loc="left", fontweight="bold")
    charts["weekday"] = save(fig, "weekday.png")

    rs = share(df[df["region"] != "Unknown"], "region")
    fig, ax = plt.subplots(figsize=(4.6, 3.8))
    ax.pie(rs.values, labels=rs.index, autopct="%1.0f%%", colors=PALETTE, wedgeprops={"width": 0.45})
    ax.set_title("Revenue share by region", fontweight="bold")
    charts["region"] = save(fig, "region_share.png")
    return charts


def insights(df, k):
    m = monthly_revenue(df)
    best_month = m.idxmax()
    cs = share(df, "category")
    ch = share(df, "channel")
    wd = weekday_avg(df)
    weekend_lift = (wd[["Saturday", "Sunday"]].mean() / wd.drop(["Saturday", "Sunday"]).mean() - 1) * 100
    holiday = df[df["order_date"].dt.month.isin([11, 12])]["revenue"].sum() / df["revenue"].sum() * 100
    return [
        f"Revenue grew <b>{k['yoy_growth_pct']}%</b> year over year.",
        f"The best month was <b>{best_month.strftime('%B %Y')}</b> with ${m.max():,.0f} in revenue.",
        f"November and December bring in <b>{holiday:.0f}%</b> of yearly revenue, so stock and marketing should be planned early.",
        f"<b>{cs.index[0]}</b> is the largest category ({cs.iloc[0]}% of revenue), followed by {cs.index[1]} ({cs.iloc[1]}%).",
        f"Weekends earn <b>{weekend_lift:.0f}%</b> more per day than weekdays.",
        f"<b>{ch.index[0]}</b> drives {ch.iloc[0]}% of revenue, while Mobile App accounts for {ch.get('Mobile App', 0)}%.",
    ]


def write_report(k, quality, charts, notes):
    cards = [("Total revenue", f"${k['total_revenue']:,.0f}"), ("Orders", f"{k['orders']:,}"), ("Customers", f"{k['customers']:,}"),
             ("Avg order value", f"${k['avg_order_value']:,.2f}"), ("YoY growth", f"{k['yoy_growth_pct']}%")]
    card_html = "".join(f"<div class='kpi'><span>{label}</span><b>{value}</b></div>" for label, value in cards)
    notes_html = "".join(f"<li>{n}</li>" for n in notes)
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sales Insights Report</title><style>
body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#f8fafc;color:#0f172a;margin:0}}
main{{max-width:1000px;margin:0 auto;padding:40px 20px}} h1{{margin:0}} .sub{{color:#64748b}}
.kpis{{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:24px 0}}
.kpi{{background:#fff;border-radius:12px;padding:14px;box-shadow:0 2px 8px rgba(0,0,0,.06)}}
.kpi span{{font-size:.8rem;color:#64748b}} .kpi b{{display:block;font-size:1.4rem;color:#2563eb}}
.card{{background:#fff;border-radius:12px;padding:16px;box-shadow:0 2px 8px rgba(0,0,0,.06);margin-bottom:16px}}
.row{{display:grid;grid-template-columns:1fr 1fr;gap:16px}} img{{width:100%}} li{{margin:6px 0}}
@media(max-width:700px){{.kpis,.row{{grid-template-columns:1fr 1fr}}}}</style></head><body><main>
<h1>📊 Sales Insights Report</h1><p class="sub">Generated {datetime.now():%d %b %Y} · {quality['clean_rows']:,} clean order lines</p>
<div class="kpis">{card_html}</div>
<div class="card"><h3>Key insights</h3><ul>{notes_html}</ul></div>
<div class="card"><img src="{charts['monthly']}" alt="Monthly revenue"></div>
<div class="card"><img src="{charts['category']}" alt="Revenue by category"></div>
<div class="row"><div class="card"><img src="{charts['products']}" alt="Top products"></div><div class="card"><img src="{charts['weekday']}" alt="Weekday revenue"></div></div>
<div class="row"><div class="card"><img src="{charts['region']}" alt="Region share"></div>
<div class="card"><h3>Data cleaning</h3><ul><li>Raw rows: {quality['raw_rows']:,}</li><li>Duplicates removed: {quality['duplicates_removed']:,}</li>
<li>Invalid quantities removed: {quality['invalid_quantity_removed']:,}</li><li>Missing regions labelled "Unknown": {quality['missing_region_filled']:,}</li></ul></div></div>
</main></body></html>"""
    os.makedirs(REPORTS, exist_ok=True)
    with open(os.path.join(REPORTS, "report.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main():
    if not os.path.exists(DATA):
        import generate_data
        os.makedirs(os.path.dirname(DATA), exist_ok=True)
        generate_data.generate().to_csv(DATA, index=False)
    df, quality = clean(pd.read_csv(DATA))
    k = kpis(df)
    charts = make_charts(df)
    notes = insights(df, k)
    write_report(k, quality, charts, notes)
    print("KPIs:", k)
    print("Cleaning:", quality)
    print("Report written to reports/report.html")


if __name__ == "__main__":
    main()
