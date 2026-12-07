"""Read one or more employee rating CSVs (Google Form responses) as one table, one row per employee.

The main ingredient form and data/employee_ratings_new_cheeses.csv (the 6 add-on cheeses, rated later) have
different columns, so their rows are stacked. Rows with the same first name are then merged into one row,
so an employee who appears in both files counts as one rater. Rows without a name are kept as they are.
"""
import pandas as pd


def read_responses(paths):
    if isinstance(paths, (str, bytes)) or not hasattr(paths, "__iter__"):
        paths = [paths]
    resp = pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)
    name = next((c for c in resp.columns if c.strip().lower() == "your first name"), None)
    if name is None:
        return resp
    named = resp[name].notna() & resp[name].astype(str).str.strip().ne("")
    key = resp[name].astype(str).str.strip().str.lower().where(named, "_row" + resp.index.astype(str))
    return resp.groupby(key, sort=False).first().reset_index(drop=True)  # first non-empty value per column
