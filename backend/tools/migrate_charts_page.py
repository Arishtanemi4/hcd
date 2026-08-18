"""One-time migration: renames charts.csv's "my-charts" page value to
"dashboard" to match the Phase 7 sidebar rename. Idempotent -- a second run
finds nothing left to migrate. Run manually once:
python -m backend.tools.migrate_charts_page"""
from backend.data_store import read_table, write_table


def main():
    df = read_table("charts")
    if df.empty:
        print("charts.csv is empty or missing -- nothing to migrate.")
        return
    mask = df["page"] == "my-charts"
    n = int(mask.sum())
    if n == 0:
        print("No rows with page='my-charts' found -- already migrated.")
        return
    df.loc[mask, "page"] = "dashboard"
    write_table("charts", df)
    print(f"Migrated {n} chart row(s): page 'my-charts' -> 'dashboard'.")


if __name__ == "__main__":
    main()
