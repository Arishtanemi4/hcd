"""Flat-file CSV storage for every table the app reads and writes. Three
small functions instead of a class, because a class here would just be
wrapping three pandas calls with no shared state worth holding."""
import pandas as pd
from backend.config import DATA_DIR


def read_table(name):
    """Loads a CSV table by name from the data directory. Returns an empty
    DataFrame if the file doesn't exist yet, so callers never need a
    try/except just to handle a fresh clone."""
    path = DATA_DIR / f"{name}.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def write_table(name, df):
    """Overwrites a CSV table with the given DataFrame."""
    path = DATA_DIR / f"{name}.csv"
    df.to_csv(path, index=False)


def append_rows(name, rows):
    """Appends new rows (a list of dicts or a DataFrame) to an existing
    table, creating it if needed."""
    path = DATA_DIR / f"{name}.csv"
    new_df = pd.DataFrame(rows)
    if path.exists():
        combined = pd.concat([pd.read_csv(path), new_df], ignore_index=True)
    else:
        combined = new_df
    combined.to_csv(path, index=False)
