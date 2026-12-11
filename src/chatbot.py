import pandas as pd
from typing import Dict, Any


def answer_question(query: str, context: Dict[str, Any]) -> str:
    """
    Context-aware analytical chatbot grounded strictly in actual dataset,
    FP-Growth frequent itemsets, association rules, and bundling recommendations.
    Never fabricates data.
    """
    q = query.lower().strip()
    df_clean: pd.DataFrame = context.get("df_clean", pd.DataFrame())
    df_items: pd.DataFrame = context.get("df_items", pd.DataFrame())
    freq_itemsets: pd.DataFrame = context.get("freq_itemsets", pd.DataFrame())
    rules_df: pd.DataFrame = context.get("rules_df", pd.DataFrame())
    bundle_df: pd.DataFrame = context.get("bundle_df", pd.DataFrame())
    min_sup: float = context.get("min_support", 0.02)
    min_conf: float = context.get("min_confidence", 0.30)

    if df_clean.empty:
        return "Dataset belum dimuat atau kosong setelah filter. Silakan periksa filter kategori dan periode transaksi."

    n_tx = len(df_clean)
    n_menus = df_items["Menu"].nunique() if not df_items.empty else 0
    total_rev = df_clean["Total Harga Num"].sum()
    avg_rev = df_clean["Total Harga Num"].mean()
    date_min = df_clean["Tanggal"].min()
    date_max = df_clean["Tanggal"].max()
    date_range_str = (
        f"{date_min.strftime('%d/%m/%Y')} s.d. {date_max.strftime('%d/%m/%Y')}"
        if pd.notna(date_min) and pd.notna(date_max)
        else "-"
    )

    # 1. Bundling / Rekomendasi
    if any(k in q for k in ["bundl", "paket", "rekomendasi", "promo", "strategi"]):
        if bundle_df.empty:
            return (
                f"Dengan **Minimum Support = {min_sup:.3f}** dan **Minimum Confidence = {min_conf:.2f}**, "
                "belum ditemukan association rules yang memenuhi syarat untuk dijadikan rekomendasi bundling. "
                "Coba turunkan nilai Minimum Support atau Minimum Confidence pada sidebar."
            )
        lines = [
            f"Berikut **Top {min(5, len(bundle_df))} Rekomendasi Bundling** berdasarkan hasil aktual FP-Growth "
            f"(Min Support: `{min_sup:.3f}`, Min Confidence: `{min_conf:.2f}`):\n"
        ]
        for idx, row in bundle_df.head(5).iterrows():
            lines.append(
                f"{idx+1}. **{row['Nama Paket']}**\n"
                f"   - Support: `{row['support']:.4f}` ({row['support']*100:.2f}%) | "
                f"Confidence: `{row['confidence']:.2%}` | Lift: `{row['lift']:.2f}` | "
                f"Conviction: `{row['conviction_clean']:.2f}`\n"
                f"   - Strategi: *{row['Strategi Promosi']}*"
            )
        return "\n".join(lines)

    # 2. Association Rules / Aturan Asosiasi / Lift / Confidence / Conviction
    if any(k in q for k in ["rule", "aturan", "asosiasi", "lift", "confidence", "conviction"]):
        if rules_df.empty:
            return (
                f"Saat ini tidak ada Association Rules yang terbentuk pada **Min Support = {min_sup:.3f}** "
                f"dan **Min Confidence = {min_conf:.2f}**. Silakan turunkan threshold di sidebar."
            )
        top_rules = rules_df.head(5)
        lines = [
            f"Ditemukan **{len(rules_df)} Association Rules** (Min Support: `{min_sup:.3f}`, Min Confidence: `{min_conf:.2f}`). "
            "Berikut 5 aturan dengan nilai **Lift** tertinggi:\n"
        ]
        for idx, r in top_rules.iterrows():
            lines.append(
                f"{idx+1}. **{r['antecedents_str']} ➔ {r['consequents_str']}**\n"
                f"   - Support: `{r['support']:.4f}` | Confidence: `{r['confidence']:.2%}` | "
                f"Lift: `{r['lift']:.2f}` | Conviction: `{r['conviction_clean']:.2f}`"
            )
        return "\n".join(lines)

    # 3. Frequent Itemsets
    if any(k in q for k in ["frequent", "itemset", "pola", "kombinasi", "support"]):
        if freq_itemsets.empty:
            return f"Tidak ada Frequent Itemsets pada Min Support `{min_sup:.3f}`. Silakan turunkan Min Support."
        multi = freq_itemsets[freq_itemsets["length"] >= 2]
        lines = [
            f"Terdapat **{len(freq_itemsets)} Frequent Itemsets** pada Min Support `{min_sup:.3f}` "
            f"({len(multi)} di antaranya merupakan kombinasi ≥ 2 menu).\n"
        ]
        target_df = multi.head(5) if not multi.empty else freq_itemsets.head(5)
        label = "Kombinasi ≥ 2 Menu Teratas" if not multi.empty else "1-Itemset Teratas"
        lines.append(f"**{label}:**")
        for idx, r in target_df.iterrows():
            lines.append(
                f"- **{r['itemsets_str']}** (Support: `{r['support']:.4f}` / `{r['support']*100:.2f}%`, Panjang: {r['length']})"
            )
        return "\n".join(lines)

    # 4. Menu terlaris / Kategori terlaris
    if any(k in q for k in ["terlaris", "populer", "favorit", "top menu", "banyak dibeli", "kategori"]):
        top_menus = df_items.groupby("Menu")["Qty"].sum().sort_values(ascending=False).head(5)
        lines = ["**Top 5 Menu Terlaris (Berdasarkan Total Kuantitas Terjual):**"]
        for m, qty in top_menus.items():
            tx_cnt = df_items[df_items["Menu"] == m]["Nomor"].nunique()
            lines.append(f"- **{m}**: `{qty:,}` porsi/gelas (muncul di `{tx_cnt:,}` transaksi)")
        return "\n".join(lines)

    # 5. Ringkasan / Overview / Dataset
    if any(k in q for k in ["ringkas", "overview", "total", "transaksi", "omzet", "pendapatan", "periode", "dataset"]):
        return (
            f"**Ringkasan Data Aktual Cafe Pantai Raden Intan:**\n"
            f"- **Periode Transaksi:** {date_range_str}\n"
            f"- **Total Transaksi:** `{n_tx:,}` transaksi\n"
            f"- **Jumlah Menu Unik:** `{n_menus}` menu\n"
            f"- **Total Omzet:** `Rp{total_rev:,.0f}`\n"
            f"- **Rata-rata Nilai Transaksi:** `Rp{avg_rev:,.0f}`\n"
            f"- **Frequent Itemsets Ditemukan:** `{len(freq_itemsets)}` (Min Support `{min_sup:.3f}`)\n"
            f"- **Association Rules Terbentuk:** `{len(rules_df)}` (Min Confidence `{min_conf:.2f}`)"
        )

    # Default helpful response grounded in actual stats
    return (
        f"Saya adalah **AI Assistant CafeBundle** yang terhubung langsung dengan hasil analisis aktual "
        f"({n_tx:,} transaksi, {n_menus} menu unik, periode {date_range_str}).\n\n"
        "Anda dapat menanyakan hal-hal berikut:\n"
        "- *\"Apa rekomendasi bundling terbaik?\"*\n"
        "- *\"Tampilkan association rules dengan lift tertinggi\"*\n"
        "- *\"Apa saja menu terlaris?\"*\n"
        "- *\"Bagaimana ringkasan dataset dan omzet?\"*\n"
        "- *\"Apa saja frequent itemsets yang ditemukan?\"*"
    )
