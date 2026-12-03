import pandas as pd

import analysis
import generate_data


def small_df():
    return pd.DataFrame({
        "order_id": [1, 1, 2, 3, 4],
        "order_date": ["2024-01-06", "2024-01-06", "2024-01-08", "2025-01-09", "2025-02-10"],
        "customer_id": ["A", "A", "B", "A", "C"],
        "region": ["North", "North", None, "South", "East"],
        "channel": ["Website"] * 5,
        "category": ["Books"] * 5,
        "product": ["Clean Code", "Clean Code", "Clean Code", "Atomic Habits", "Atomic Habits"],
        "unit_price": [10.0, 10.0, 20.0, 5.0, 8.0],
        "quantity": [2, 2, 1, -1, 3],
        "discount": [0.0, 0.0, 0.5, 0.0, 0.0],
    })


def test_clean_removes_bad_rows_and_adds_revenue():
    df, report = analysis.clean(small_df())
    assert report == {"raw_rows": 5, "duplicates_removed": 1, "invalid_quantity_removed": 1,
                      "missing_region_filled": 1, "clean_rows": 3}
    assert list(df["revenue"]) == [20.0, 10.0, 24.0]
    assert "Unknown" in set(df["region"])


def test_kpis():
    df, _ = analysis.clean(small_df())
    k = analysis.kpis(df)
    assert k["total_revenue"] == 54.0
    assert k["orders"] == 3
    assert k["customers"] == 3
    assert k["avg_order_value"] == 18.0
    assert k["yoy_growth_pct"] == round((24 / 30 - 1) * 100, 1)


def test_generator_is_reproducible_and_dirty():
    a = generate_data.generate(n_days=30)
    b = generate_data.generate(n_days=30)
    pd.testing.assert_frame_equal(a, b)
    assert a.duplicated().sum() > 0
    assert (a["quantity"] < 0).any()


def test_full_pipeline_writes_report(tmp_path, monkeypatch):
    monkeypatch.setattr(analysis, "DATA", str(tmp_path / "orders.csv"))
    monkeypatch.setattr(analysis, "REPORTS", str(tmp_path / "reports"))
    monkeypatch.setattr(analysis, "FIGS", str(tmp_path / "reports" / "figures"))
    generate_data.generate(n_days=400).to_csv(tmp_path / "orders.csv", index=False)
    analysis.main()
    assert (tmp_path / "reports" / "report.html").exists()
    assert len(list((tmp_path / "reports" / "figures").glob("*.png"))) == 5
