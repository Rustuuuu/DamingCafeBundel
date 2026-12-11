import re
import pandas as pd
import numpy as np
from typing import Tuple, Optional


def parse_menu_items(menu_str: str) -> list[Tuple[str, int]]:
    """Parse 'Menu A (1), Americano (Hot) (2)' into [('Menu A', 1), ('Americano (Hot)', 2)]."""
    if pd.isna(menu_str):
        return []
    items = []
    for token in str(menu_str).split(","):
        token = token.strip()
        if not token:
            continue
        match = re.match(r"^(.+?)\s*\((\d+)\)$", token)
        if match:
            name = match.group(1).strip()
            qty = int(match.group(2))
            items.append((name, qty))
        else:
            items.append((token, 1))
    return items


def clean_currency(val) -> float:
    """Convert 'Rp57,000' or numeric values to float."""
    if pd.isna(val):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    cleaned = re.sub(r"[^\d]", "", str(val))
    return float(cleaned) if cleaned else 0.0


def load_dataset(source) -> pd.DataFrame:
    """Load Excel dataset from path or uploaded file-like object."""
    xl = pd.ExcelFile(source, engine="openpyxl")
    sheet_name = "Data Penjualan" if "Data Penjualan" in xl.sheet_names else xl.sheet_names[0]
    df = pd.read_excel(xl, sheet_name=sheet_name)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def preprocess_transactions(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Clean raw transaction data, explode menu items, and build boolean transaction-item matrix.
    Returns:
        df_clean: cleaned transaction-level DataFrame
        df_items: exploded item-level DataFrame
        basket_matrix: boolean DataFrame (index=Nomor, columns=unique Menu)
    """
    df_clean = df.copy()
    df_clean["Nomor"] = df_clean["Nomor"].astype(str).str.strip()
    df_clean["Tanggal"] = pd.to_datetime(df_clean["Tanggal"], dayfirst=True, errors="coerce")
    df_clean["Total Harga Num"] = df_clean["Total Harga"].apply(clean_currency)
    df_clean["Kategori List"] = (
        df_clean["Kategori"]
        .fillna("")
        .astype(str)
        .apply(lambda x: [k.strip() for k in x.split(",") if k.strip()])
    )
    df_clean["Parsed Items"] = df_clean["Nama Menu & Jumlah"].apply(parse_menu_items)
    df_clean["Jumlah Item"] = df_clean["Parsed Items"].apply(lambda items: sum(q for _, q in items))
    df_clean["Jumlah Menu Unik"] = df_clean["Parsed Items"].apply(lambda items: len(set(m for m, _ in items)))

    # Explode to item-level DataFrame
    rows = []
    for _, row in df_clean.iterrows():
        for menu, qty in row["Parsed Items"]:
            rows.append(
                {
                    "Nomor": row["Nomor"],
                    "Tanggal": row["Tanggal"],
                    "Nama Pembeli": row["Nama Pembeli"],
                    "Kategori Transaksi": row["Kategori"],
                    "Menu": menu,
                    "Qty": qty,
                    "Total Harga Transaksi": row["Total Harga Num"],
                }
            )
    df_items = pd.DataFrame(rows)

    # Build transaction-item matrix (boolean)
    if df_items.empty:
        basket_matrix = pd.DataFrame()
    else:
        basket = (
            df_items.groupby(["Nomor", "Menu"])["Qty"]
            .sum()
            .unstack(fill_value=0)
        )
        basket_matrix = basket > 0

    return df_clean, df_items, basket_matrix
