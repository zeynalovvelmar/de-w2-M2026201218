"""Həftə 2 — Tapşırıq 2: Addım-addım data təmizləmə pipeline-ı və cleaning_log.csv."""

from pathlib import Path
import pandas as pd

CUSTOMERS_PATH = Path("customers_2026201218.jsonl")
ORDERS_PATH = Path("orders_2026201218.csv")
LOG_PATH = Path("cleaning_log.csv")


def log_step(log: list[dict], step: str, before: int, after: int, affected: int, reason: str) -> None:
    log.append({
        "addım": step,
        "əvvəl_sətir": before,
        "sonra_sətir": after,
        "təsir_edən_sətir": affected,
        "səbəb": reason,
    })


def deduplicate(customers: pd.DataFrame, orders: pd.DataFrame, log: list[dict]):
    """Addım 1 (Unikallıq): Müştəri və sifariş dublikatlarının silinməsi."""
    c_before = len(customers)
    customers = customers.drop_duplicates(subset=["customer_id"], keep="first").copy()
    log_step(
        log, "customers_dedup", c_before, len(customers),
        c_before - len(customers), "Unikallıq: təkrarlanan customer_id sətirləri silindi"
    )

    o_before = len(orders)
    orders = orders.drop_duplicates(subset=["order_id"], keep="first").copy()
    log_step(
        log, "orders_dedup", o_before, len(orders),
        o_before - len(orders), "Unikallıq: təkrarlanan order_id sətirləri silindi"
    )
    return customers, orders


def run_cleaning() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    log: list[dict] = []
    customers = pd.read_json(CUSTOMERS_PATH, lines=True)
    orders = pd.read_csv(ORDERS_PATH, keep_default_na=False)
    customers, orders = deduplicate(customers, orders, log)
    return customers, orders, pd.DataFrame(log)


if __name__ == "__main__":
    _, _, log_df = run_cleaning()
    print(log_df.to_string(index=False))
