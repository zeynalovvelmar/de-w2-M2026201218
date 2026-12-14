"""Həftə 2 — Tapşırıq 1: Xam müştəri və sifariş fayllarının ilkin profili."""

from pathlib import Path
import unicodedata
import pandas as pd

CUSTOMERS_PATH = Path("customers_2026201218.jsonl")
ORDERS_PATH = Path("orders_2026201218.csv")


def main() -> None:
    customers = pd.read_json(CUSTOMERS_PATH, lines=True)
    orders = pd.read_csv(ORDERS_PATH, keep_default_na=False)

    print("=== CUSTOMERS (customers_2026201218.jsonl) ===")
    print("shape:", customers.shape)
    customers.info()
    print("\nisna().sum():\n", customers.isna().sum())
    print("\ncity value_counts():\n", customers["city"].value_counts(dropna=False))
    print("\nduplicated customer_id:", customers["customer_id"].duplicated().sum())
    print("exact duplicated rows:", customers.duplicated().sum())
    print("\nTəsadüfi 5 müştəri (sample):\n", customers.sample(5, random_state=1).to_string(index=False))

    # Maraqlı məsləhət: Unicode NFC normallaşdırma yoxlaması
    non_nfc = [c for c in customers["city"].dropna().unique() if c != unicodedata.normalize("NFC", c)]
    print(f"\nUnicode NFC fərqli şəhər adları: {non_nfc} (nümunə UTF-8 baytları: 'Bakı' -> {'Bakı'.encode()})")

    print("\n=== ORDERS (orders_2026201218.csv) ===")
    print("shape:", orders.shape)
    orders.info()
    print("\nisna().sum() (xam):\n", orders.isna().sum())
    print("amount == 'N/A' sayı:", (orders["amount"] == "N/A").sum())
    print("\nstatus value_counts():\n", orders["status"].value_counts(dropna=False))
    print("\nduplicated order_id:", orders["order_id"].duplicated().sum())
    print("exact duplicated rows:", orders.duplicated().sum())

    num_amt = pd.to_numeric(orders["amount"], errors="coerce")
    print("\namount statistikası (numeric):")
    print("  NaN (N/A):", num_amt.isna().sum())
    print("  mənfi (< 0):", (num_amt < 0).sum())
    print("  quantiles (50%, 99%, 99.5%, 99.7%, 99.8%, max):")
    for q in [0.5, 0.99, 0.995, 0.997, 0.998, 1.0]:
        print(f"    p{q*100:.1f}: {num_amt[num_amt > 0].quantile(q):.2f}")

    dates = pd.to_datetime(orders["order_date"], format="%d.%m.%Y", errors="coerce")
    print("\norder_date min / max:", dates.min().date(), "/", dates.max().date())
    print("2027+ gələcək tarixlər:", (dates > pd.Timestamp("2026-12-31")).sum())
    print("\nTəsadüfi 10 sifariş (sample(15, random_state=1) ilk 10):\n",
          orders.sample(15, random_state=1).head(10).to_string(index=False))


if __name__ == "__main__":
    main()
