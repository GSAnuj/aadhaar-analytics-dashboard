import pandas as pd


def find_column(df: pd.DataFrame, keywords: list[str]) -> str | None:
    """
    Safely find a column in df that matches any keyword.
    Returns column name or None.
    """
    for col in df.columns:
        col_norm = col.lower().replace(" ", "").replace("_", "")
        for key in keywords:
            key_norm = key.lower().replace(" ", "").replace("_", "")
            if key_norm in col_norm:
                return col
    return None
