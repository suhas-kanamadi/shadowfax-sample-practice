import re
from datetime import date
import pandas as pd

FINE_PER_DAY = 5


def normalize_member_id(member_id: str) -> str:
    """Normalize typos like M014 -> M14 by stripping leading zeros after the prefix."""
    cleaned = str(member_id).strip().upper()
    match = re.match(r"^([A-Z]+)0*(\d+)$", cleaned)
    if match:
        return f"{match.group(1)}{int(match.group(2))}"
    return cleaned


def parse_mixed_date(val) -> pd.Timestamp:
    """Explicitly parse YYYY-MM-DD and DD/MM/YYYY without silent month/day swaps."""
    if pd.isna(val) or str(val).strip() == "":
        return pd.NaT
    val_str = str(val).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return pd.to_datetime(val_str, format=fmt)
        except ValueError:
            continue
    return pd.NaT


def load_and_clean_loans(csv_path: str, as_of_date: date | None = None) -> tuple[pd.DataFrame, dict]:
    """Load loans CSV, normalize IDs/dates, deduplicate, and compute per-loan fines."""
    as_of = pd.Timestamp(as_of_date or date.today())
    raw_df = pd.read_csv(csv_path)

    df = raw_df.copy()
    original_member_ids = df["member_id"].astype(str).str.strip()
    df["member_id"] = df["member_id"].apply(normalize_member_id)
    normalized_id_count = int((original_member_ids != df["member_id"]).sum())

    for col in ("borrowed_date", "due_date", "returned_date"):
        df[col] = df[col].apply(parse_mixed_date)

    rows_before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = rows_before - len(df)

    df["is_currently_out"] = df["returned_date"].isna()
    df["is_overdue"] = df["is_currently_out"] & (df["due_date"] < as_of)

    # Fine applies to all late books (both returned late and currently overdue)
    effective_return = df["returned_date"].fillna(as_of)
    df["days_late"] = (effective_return - df["due_date"]).dt.days.clip(lower=0).astype(int)
    df["fine_rs"] = df["days_late"] * FINE_PER_DAY

    stats = {
        "raw_rows": rows_before,
        "clean_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "normalized_id_count": normalized_id_count,
        "as_of_date": as_of.strftime("%Y-%m-%d"),
    }
    return df, stats


def build_member_summary(loans_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate loans per member: books out, overdue books, and total fine."""
    summary = (
        loans_df.groupby("member_id", as_index=False)
        .agg(
            books_currently_out=("is_currently_out", "sum"),
            overdue_books=("is_overdue", "sum"),
            total_fine_rs=("fine_rs", "sum"),
        )
        .sort_values(by=["total_fine_rs", "member_id"], ascending=[False, True])
        .reset_index(drop=True)
    )
    return summary


if __name__ == "__main__":
    loans, audit = load_and_clean_loans("sample-loans.csv")
    print("Audit:", audit)
    print("\nMember Summary:")
    print(build_member_summary(loans).to_string(index=False))