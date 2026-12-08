from datetime import date
import streamlit as st
from processor import FINE_PER_DAY, build_member_summary, load_and_clean_loans

st.set_page_config(page_title="Library Loan & Fine Tracker", layout="wide")
st.title("College Library — Member Loans & Fines")

# Sidebar controls (handy for live demos and quick edits)
st.sidebar.header("Filters & Settings")
as_of = st.sidebar.date_input("Calculate fines as of", value=date.today())
only_overdue = st.sidebar.checkbox("Show only members with overdue books", value=False)
search_member = st.sidebar.text_input("Search Member ID (e.g., M12)").strip().upper()

loans_df, stats = load_and_clean_loans("sample-loans.csv", as_of_date=as_of)
summary_df = build_member_summary(loans_df)

# Apply filters
filtered_df = summary_df.copy()
if only_overdue:
    filtered_df = filtered_df[filtered_df["overdue_books"] > 0]
if search_member:
    filtered_df = filtered_df[filtered_df["member_id"].str.contains(search_member, na=False)]

# Top KPI Row
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Members", len(summary_df))
c2.metric("Books Currently Out", int(summary_df["books_currently_out"].sum()))
c3.metric("Overdue Books", int(summary_df["overdue_books"].sum()))
c4.metric("Total Fines (₹)", f"₹{int(summary_df['total_fine_rs'].sum())}")

st.subheader("Per-Member Summary")
st.dataframe(
    filtered_df.rename(
        columns={
            "member_id": "Member ID",
            "books_currently_out": "Books Currently Out",
            "overdue_books": "Overdue Books",
            "total_fine_rs": f"Total Fine (₹{FINE_PER_DAY}/day)",
        }
    ),
    use_container_width=True,
    hide_index=True,
)

# Transparency section for the panel
with st.expander("Data Cleaning Audit & Cleaned Loan Records"):
    st.write(
        f"**Raw rows:** {stats['raw_rows']} | "
        f"**Duplicates removed:** {stats['duplicates_removed']} | "
        f"**ID typos normalized:** {stats['normalized_id_count']} | "
        f"**Clean rows:** {stats['clean_rows']}"
    )
    st.dataframe(loans_df, use_container_width=True, hide_index=True)