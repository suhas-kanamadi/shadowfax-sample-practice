# Library Loan & Fine Tracker

## How to run
```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py


Assumptions I made

    Member ID typos (M014 vs M14): Normalized all IDs by stripping leading zeros after the letter prefix so M014 and M14 merge into M14.

    Duplicate rows: Deduplicated exact matching rows after normalizing IDs and dates so duplicates written in different formats are still caught.

    Mixed date formats: Parsed YYYY-MM-DD and DD/MM/YYYY explicitly in that order rather than relying on locale-dependent inference.

    Fine scope: Applied the ₹5/day fine to all late loans—both currently overdue books (counted as of today) and books returned past their due date.

One thing the AI got wrong and how I caught it

The initial pandas date-parsing approach used pd.to_datetime() without explicit format handling, which risks silently swapping day and month on DD/MM/YYYY rows like 03/11/2026 (reading Nov 3 as March 11). I caught it by inspecting the raw CSV first and checking individual row fine calculations by hand, then replaced it with an explicit two-format parser (%Y-%m-%d, then %d/%m/%Y).
One bug I hit and how I fixed it

Running deduplication before normalizing IDs and dates leaves logically identical rows behind if they use different formats. Moving drop_duplicates() strictly after normalize_member_id() and parse_mixed_date() fixed the ordering issue.
What I would do with more time

    Add pytest unit tests covering edge cases (invalid dates, negative days late, leap years, and malformed IDs).

    Separate "Current Active Fine" vs. "Historical Late Return Fine" into distinct columns so librarians can track paid vs. unpaid dues.

    Add CSV upload support and a quarantine table for unparseable rows instead of silently coercing them to NaT.