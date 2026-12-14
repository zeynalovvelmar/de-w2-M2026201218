"""Həftə 2 — Tapşırıq 2: Addım-addım data təmizləmə pipeline-ı və cleaning_log.csv."""

from pathlib import Path
import re
import unicodedata
import pandas as pd

CUSTOMERS_PATH = Path("customers_2026201218.jsonl")
ORDERS_PATH = Path("orders_2026201218.csv")
LOG_PATH = Path("cleaning_log.csv")
MAX_VALID_DATE = pd.Timestamp("2026-12-31")
MAX_VALID_AMOUNT = 1200.0  # normal paylanma <= 1132.35; 500x xətalı outlier-lər >= 1285.0

CITY_MAP = {
    "bakı": "Bakı",
    "baku": "Bakı",
    "baki": "Bakı",
    "gəncə": "Gəncə",
    "gence": "Gəncə",
    "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt",
    "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran",
    "lankaran": "Lənkəran",
}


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


def _normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", str(raw))
    if digits.startswith("994") and len(digits) == 12:
        prefix, body = digits[3:5], digits[5:]
    elif digits.startswith("0") and len(digits) == 10:
        prefix, body = digits[1:3], digits[3:]
    else:
        return str(raw).strip()
    return f"+994 {prefix} {body}"


def normalize_formats(customers: pd.DataFrame, orders: pd.DataFrame, log: list[dict]):
    """Addım 2 (Ardıcıllıq): Şəhər adları, telefon formatı və status vahidləşdirilməsi."""
    old_city = customers["city"].copy()
    customers["city"] = (
        customers["city"]
        .map(lambda s: unicodedata.normalize("NFC", str(s)).strip().lower())
        .map(CITY_MAP)
    )
    log_step(
        log, "customers_city_normalize", len(customers), len(customers),
        int((old_city != customers["city"]).sum()),
        "Ardıcıllıq: şəhər adları (BAKU, baki, boşluq və s.) 4 standart ada gətirildi"
    )

    old_phone = customers["phone"].copy()
    customers["phone"] = customers["phone"].map(_normalize_phone)
    log_step(
        log, "customers_phone_normalize", len(customers), len(customers),
        int((old_phone != customers["phone"]).sum()),
        "Ardıcıllıq: telefon nömrələri '+994 XX XXXXXXX' standartına çevrildi"
    )

    old_status = orders["status"].copy()
    orders["status"] = orders["status"].str.strip().str.lower()
    log_step(
        log, "orders_status_normalize", len(orders), len(orders),
        int((old_status != orders["status"]).sum()),
        "Ardıcıllıq: status dəyərləri kiçik hərfə gətirildi (Completed -> completed)"
    )
    return customers, orders


def validate_amounts_and_dates(orders: pd.DataFrame, log: list[dict]) -> pd.DataFrame:
    """Addım 3 (Düzgünlük və Vaxtında olma): N/A, mənfi məbləğ və gələcək tarixlərin silinməsi."""
    orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
    before = len(orders)
    orders = orders.dropna(subset=["amount"]).copy()
    log_step(
        log, "orders_amount_na_drop", before, len(orders),
        before - len(orders), "Tamlıq/Düzgünlük: 'N/A' (boş) məbləğli sifarişlər silindi"
    )

    before = len(orders)
    orders = orders[orders["amount"] > 0].copy()
    log_step(
        log, "orders_amount_negative_drop", before, len(orders),
        before - len(orders), "Düzgünlük: mənfi (<= 0) məbləğli sifarişlər silindi"
    )

    orders["order_date"] = pd.to_datetime(orders["order_date"], format="%d.%m.%Y", errors="coerce")
    before = len(orders)
    orders = orders[orders["order_date"].notna() & (orders["order_date"] <= MAX_VALID_DATE)].copy()
    log_step(
        log, "orders_future_date_drop", before, len(orders),
        before - len(orders), "Vaxtında olma: 2026-12-31-dən sonrakı (15.03.2027) gələcək tarixlər silindi"
    )
    return orders


def handle_completeness_and_outliers(customers: pd.DataFrame, orders: pd.DataFrame, log: list[dict]):
    """Addım 4 (Tamlıq və Dəqiqlik): Boş email qeydiyyatı və 500x outlier-lərin silinməsi."""
    missing_emails = int(customers["email"].isna().sum())
    log_step(
        log, "customers_email_null_keep", len(customers), len(customers),
        missing_emails,
        "Tamlıq: boş email-li müştərilər saxlanıldı (gəlir/şəhər analizinə mane olmur)"
    )

    before = len(orders)
    orders = orders[orders["amount"] <= MAX_VALID_AMOUNT].copy()
    log_step(
        log, "orders_amount_outlier_drop", before, len(orders),
        before - len(orders),
        f"Dəqiqlik: ekstremal 500x xətalı outlier-lər (amount > {MAX_VALID_AMOUNT:.0f}) silindi"
    )
    return customers, orders


def run_cleaning(save_log: bool = False) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    log: list[dict] = []
    customers = pd.read_json(CUSTOMERS_PATH, lines=True)
    orders = pd.read_csv(ORDERS_PATH, keep_default_na=False)
    customers, orders = deduplicate(customers, orders, log)
    customers, orders = normalize_formats(customers, orders, log)
    orders = validate_amounts_and_dates(orders, log)
    customers, orders = handle_completeness_and_outliers(customers, orders, log)
    log_df = pd.DataFrame(log)
    if save_log:
        log_df.to_csv(LOG_PATH, index=False, encoding="utf-8")
    return customers, orders, log_df


if __name__ == "__main__":
    c_df, o_df, log_df = run_cleaning(save_log=True)
    print(log_df.to_string(index=False))
    print(f"\nTəmiz müştərilər: {len(c_df):,} | Təmiz sifarişlər (merge-dən əvvəl): {len(o_df):,}")
