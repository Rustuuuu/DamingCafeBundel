import io
import pandas as pd
from fpdf import FPDF
from typing import Dict


def export_to_csv(df: pd.DataFrame) -> bytes:
    """Export a DataFrame to UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8-sig")


def export_to_excel(sheets: Dict[str, pd.DataFrame]) -> bytes:
    """Export multiple DataFrames to a multi-sheet Excel workbook."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name, df in sheets.items():
            safe_name = sheet_name[:31]
            if df is not None and not df.empty:
                df.to_excel(writer, sheet_name=safe_name, index=False)
            else:
                pd.DataFrame({"Info": ["Tidak ada data"]}).to_excel(
                    writer, sheet_name=safe_name, index=False
                )
    return output.getvalue()


def export_to_pdf(
    summary: Dict[str, str],
    freq_df: pd.DataFrame,
    rules_df: pd.DataFrame,
    bundle_df: pd.DataFrame,
) -> bytes:
    """Generate a clean PDF summary report using fpdf2."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Title
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(30, 58, 138)
    pdf.cell(
        0,
        10,
        "Laporan Analisis FP-Growth - Cafe Pantai Raden Intan",
        ln=True,
        align="C",
    )
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(
        0,
        6,
        "CafeBundle: Rekomendasi Bundling Menu Berbasis Association Rules",
        ln=True,
        align="C",
    )
    pdf.ln(6)

    # Summary Section
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(13, 148, 136)
    pdf.cell(0, 8, "1. Ringkasan Dataset & Parameter", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(30, 30, 30)
    for k, v in summary.items():
        pdf.cell(0, 6, f"- {k}: {v}", ln=True)
    pdf.ln(4)

    # Top Frequent Itemsets
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(13, 148, 136)
    pdf.cell(0, 8, "2. Top 10 Frequent Itemsets", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(30, 30, 30)
    if freq_df is not None and not freq_df.empty:
        for idx, row in freq_df.head(10).iterrows():
            txt = f"{idx+1}. {row['itemsets_str']} | Support: {row['support']:.4f} (Len: {row['length']})"
            pdf.cell(0, 5, txt[:110], ln=True)
    else:
        pdf.cell(0, 5, "Tidak ada frequent itemsets.", ln=True)
    pdf.ln(4)

    # Top Association Rules
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(13, 148, 136)
    pdf.cell(0, 8, "3. Top 10 Association Rules", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(30, 30, 30)
    if rules_df is not None and not rules_df.empty:
        for idx, row in rules_df.head(10).iterrows():
            txt = (
                f"{idx+1}. {row['antecedents_str']} -> {row['consequents_str']} | "
                f"Sup: {row['support']:.3f}, Conf: {row['confidence']:.2%}, Lift: {row['lift']:.2f}"
            )
            pdf.cell(0, 5, txt[:110], ln=True)
    else:
        pdf.cell(0, 5, "Tidak ada association rules.", ln=True)
    pdf.ln(4)

    # Top Bundling Recommendations
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(13, 148, 136)
    pdf.cell(0, 8, "4. Rekomendasi Bundling Menu", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(30, 30, 30)
    if bundle_df is not None and not bundle_df.empty:
        for idx, row in bundle_df.head(10).iterrows():
            txt = f"{idx+1}. {row['Nama Paket']} | {row['Strategi Promosi']}"
            pdf.cell(0, 5, txt[:110], ln=True)
    else:
        pdf.cell(0, 5, "Tidak ada rekomendasi bundling.", ln=True)

    return bytes(pdf.output())
