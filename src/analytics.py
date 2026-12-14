"""Həftə 2 — Tapşırıq 3 və 4: Birləşdirmə (validate/indicator) və analitik cədvəllər."""

import pandas as pd
from clean_pipeline import CUSTOMERS_PATH, LOG_PATH, run_cleaning


def build_merged_and_analytics():
    customers, orders, log_df = run_cleaning(save_log=False)

    # Tapşırıq 3: validate="many_to_one" və indicator=True ilə birləşdirmə
    merged = orders.merge(
        customers, on="customer_id", how="left", validate="many_to_one", indicator=True
    )
    orphan_mask = merged["_merge"] == "left_only"
    orphan_count = int(orphan_mask.sum())
    orphan_rev_completed = float(
        merged.loc[orphan_mask & (merged["status"] == "completed"), "amount"].sum()
    )

    clean_merged = merged.loc[~orphan_mask].drop(columns=["_merge"]).copy()
    log_df = pd.concat(
        [
            log_df,
            pd.DataFrame([{
                "addım": "orders_orphan_customer_drop",
                "əvvəl_sətir": len(merged),
                "sonra_sətir": len(clean_merged),
                "təsir_edən_sətir": orphan_count,
                "səbəb": "Tamlıq/İstinad bütövlüyü: müştərisi tapılmayan (left_only) yetim sifarişlər silindi",
            }]),
        ],
        ignore_index=True,
    )
    log_df.to_csv(LOG_PATH, index=False, encoding="utf-8")

    # Tapşırıq 4(a): Şəhər x ay gəlir pivot cədvəli (yalnız tamamlanmış sifarişlər)
    completed = clean_merged[clean_merged["status"] == "completed"].copy()
    completed["month"] = completed["order_date"].dt.month
    pivot = completed.pivot_table(
        index="city", columns="month", values="amount", aggfunc="sum", fill_value=0.0
    ).sort_index()

    # Tapşırıq 4(b): Müştərinin 1-ci və 2-ci sifarişi arasındakı günlərin medianası
    def median_gap_days(df: pd.DataFrame) -> float:
        ordered = df.sort_values(["customer_id", "order_date", "order_id"])
        top2 = ordered.groupby("customer_id").head(2).copy()
        top2["rank"] = top2.groupby("customer_id").cumcount()
        pair = top2.pivot(index="customer_id", columns="rank", values="order_date").dropna()
        return float((pair[1] - pair[0]).dt.days.median())

    median_days_all = median_gap_days(clean_merged)
    median_days_completed = median_gap_days(completed)

    # Tapşırıq 4(c): Gəlirin ən çox olduğu ay və şəhər
    month_totals = pivot.sum(axis=0)
    city_totals = pivot.sum(axis=1)
    top_month = int(month_totals.idxmax())
    top_month_rev = float(month_totals.max())
    top_city = str(city_totals.idxmax())
    top_city_rev = float(city_totals.max())
    stacked = pivot.stack()
    top_cell_city, top_cell_month = stacked.idxmax()
    top_cell_rev = float(stacked.max())

    # Maraqlı sual: Müştəri dublikatları silinməsəydi gəlir nə qədər şişərdi?
    raw_cust = pd.read_json(CUSTOMERS_PATH, lines=True)
    inflated = orders.merge(raw_cust, on="customer_id", how="inner")
    inflated_rev = float(inflated.loc[inflated["status"] == "completed", "amount"].sum())
    clean_rev = float(completed["amount"].sum())

    return {
        "orphan_count": orphan_count,
        "orphan_rev_completed": orphan_rev_completed,
        "clean_orders_count": len(clean_merged),
        "completed_orders_count": len(completed),
        "pivot": pivot,
        "median_days_all": median_days_all,
        "median_days_completed": median_days_completed,
        "top_month": (top_month, top_month_rev),
        "top_city": (top_city, top_city_rev),
        "top_cell": (top_cell_city, int(top_cell_month), top_cell_rev),
        "clean_rev": clean_rev,
        "inflated_rev": inflated_rev,
    }


def main() -> None:
    r = build_merged_and_analytics()
    print("=== TAPŞIRIQ 3: BİRLƏŞDİRMƏ (validate='many_to_one', indicator=True) ===")
    print(f"Yetim sifariş sayı (left_only): {r['orphan_count']:,} "
          f"(tamamlanmış gəlir payı: {r['orphan_rev_completed']:,.2f})")
    print(f"Final təmiz sifariş sayı: {r['clean_orders_count']:,} "
          f"(tamamlanmış: {r['completed_orders_count']:,})")

    print("\n=== TAPŞIRIQ 4(a): ŞƏHƏR × AY GƏLİR PİVOT CƏDVƏLİ (TAMAMLANMIŞ) ===")
    print(r["pivot"].round(2).to_string())

    print("\n=== TAPŞIRIQ 4(b): 1-Cİ VƏ 2-Cİ SİFARİŞ ARASINDAKI GÜNLƏRİN MEDİANASI ===")
    print(f"Bütün etibarlı sifarişlər üzrə mediana: {r['median_days_all']:.1f} gün")
    print(f"Yalnız tamamlanmış sifarişlər üzrə mediana: {r['median_days_completed']:.1f} gün")

    print("\n=== TAPŞIRIQ 4(c): ƏN ÇOX GƏLİR OLAN AY VƏ ŞƏHƏR ===")
    print(f"Ən yüksək gəlirli ay: {r['top_month'][0]:02d}-ci ay ({r['top_month'][1]:,.2f})")
    print(f"Ən yüksək gəlirli şəhər: {r['top_city'][0]} ({r['top_city'][1]:,.2f})")
    print(f"Ən yüksək (şəhər, ay) xanası: {r['top_cell'][0]}, "
          f"{r['top_cell'][1]:02d}-ci ay ({r['top_cell'][2]:,.2f})")

    diff = r["inflated_rev"] - r["clean_rev"]
    pct = diff / r["clean_rev"] * 100
    print("\n=== MARAQLI SUAL: MÜŞTƏRİ DUBLİKATLARININ GƏLİRƏ TƏSİRİ ===")
    print(f"Təmiz tamamlanmış gəlir: {r['clean_rev']:,.2f}")
    print(f"Dublikat müştərilərlə şişmiş gəlir: {r['inflated_rev']:,.2f} "
          f"(+{diff:,.2f} / +{pct:.2f}% süni artım)")


if __name__ == "__main__":
    main()
