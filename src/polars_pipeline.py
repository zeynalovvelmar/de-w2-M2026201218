"""Həftə 2 — Tapşırıq 5: Təmizləmə + 4(a) Polars Lazy API ilə və pandas müqayisəsi."""

from datetime import date
import time
import polars as pl
import pandas as pd

from clean_pipeline import CITY_MAP, CUSTOMERS_PATH, MAX_VALID_AMOUNT, ORDERS_PATH, run_cleaning

RUNS = 3


def build_polars_lazy_plan() -> pl.LazyFrame:
    """Təmizləmə + birləşdirmə + 4(a) aylıq şəhər gəlirini Polars LazyFrame kimi qurur."""
    customers_lf = (
        pl.scan_ndjson(CUSTOMERS_PATH)
        .unique(subset=["customer_id"], keep="first")
        .with_columns(
            pl.col("city")
            .str.strip_chars()
            .str.to_lowercase()
            .replace_strict(CITY_MAP)
            .alias("city")
        )
        .select(["customer_id", "city"])
    )

    orders_lf = (
        pl.scan_csv(ORDERS_PATH, schema_overrides={"amount": pl.String, "order_date": pl.String})
        .unique(subset=["order_id"], keep="first")
        .with_columns(
            pl.col("status").str.strip_chars().str.to_lowercase().alias("status"),
            pl.col("amount").cast(pl.Float64, strict=False).alias("amount"),
            pl.col("order_date").str.to_date("%d.%m.%Y", strict=False).alias("order_date"),
        )
        .filter(
            pl.col("amount").is_not_null()
            & (pl.col("amount") > 0)
            & (pl.col("amount") <= MAX_VALID_AMOUNT)
            & pl.col("order_date").is_not_null()
            & (pl.col("order_date") <= date(2026, 12, 31))
            & (pl.col("status") == "completed")
        )
        .with_columns(pl.col("order_date").dt.month().alias("month"))
    )

    return (
        orders_lf.join(customers_lf, on="customer_id", how="inner")
        .group_by(["city", "month"])
        .agg(pl.col("amount").sum().alias("revenue"))
        .sort(["city", "month"])
    )


def run_polars_pivot() -> pd.DataFrame:
    df = build_polars_lazy_plan().collect()
    piv = (
        df.pivot(on="month", index="city", values="revenue")
        .sort("city")
        .to_pandas()
        .set_index("city")
    )
    piv.columns = [int(c) for c in piv.columns]
    return piv.reindex(sorted(piv.columns), axis=1)


def run_pandas_pivot() -> pd.DataFrame:
    customers, orders, _ = run_cleaning(save_log=False)
    merged = orders.merge(customers, on="customer_id", how="inner", validate="many_to_one")
    completed = merged[merged["status"] == "completed"].copy()
    completed["month"] = completed["order_date"].dt.month
    return completed.pivot_table(
        index="city", columns="month", values="amount", aggfunc="sum", fill_value=0.0
    ).sort_index()


def avg_time(fn, runs: int = RUNS) -> tuple[pd.DataFrame, float]:
    times = []
    res = None
    for _ in range(runs):
        t0 = time.perf_counter()
        res = fn()
        times.append(time.perf_counter() - t0)
    return res, sum(times) / runs


def main() -> None:
    lf = build_polars_lazy_plan()
    print("=== POLARS OPTIMIZED EXECUTION PLAN (explain) ===")
    print(lf.explain(optimized=True))

    pd_pivot, pd_time = avg_time(run_pandas_pivot)
    pl_pivot, pl_time = avg_time(run_polars_pivot)

    max_diff = float((pd_pivot - pl_pivot).abs().to_numpy().max())
    exact_cents = bool((pd_pivot.round(2) == pl_pivot.round(2)).all().all())

    print("=== PANDAS vs POLARS LAZY API (3 ölçmənin ortası) ===")
    print(f"pandas orta müddət:      {pd_time:.4f} s")
    print(f"Polars Lazy orta müddət: {pl_time:.4f} s")
    print(f"Sürət fərqi:             Polars {pd_time / pl_time:.2f}x daha sürətlidir")
    print(f"Nəticələrin eyniliyi:    maks fərq={max_diff:.2e}, qəpik dəqiqliyi ilə eyni={exact_cents}")


if __name__ == "__main__":
    main()
