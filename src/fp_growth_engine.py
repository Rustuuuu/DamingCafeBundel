import pandas as pd
import numpy as np
from mlxtend.frequent_patterns import fpgrowth, association_rules
from typing import Tuple, Dict, List, Any


def run_fpgrowth_analysis(
    basket_matrix: pd.DataFrame,
    min_support: float = 0.02,
    min_confidence: float = 0.3,
    max_len: int | None = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Run FP-Growth and generate Association Rules using mlxtend.
    Returns:
        freq_itemsets: DataFrame with itemsets, support, length, and readable itemset string
        rules_df: DataFrame with antecedents, consequents, support, confidence, lift, conviction
    """
    if basket_matrix.empty or len(basket_matrix) == 0:
        return pd.DataFrame(), pd.DataFrame()

    freq_itemsets = fpgrowth(
        basket_matrix,
        min_support=min_support,
        use_colnames=True,
        max_len=max_len,
    )

    if freq_itemsets.empty:
        return pd.DataFrame(), pd.DataFrame()

    freq_itemsets["length"] = freq_itemsets["itemsets"].apply(len)
    freq_itemsets["itemsets_str"] = freq_itemsets["itemsets"].apply(
        lambda x: ", ".join(sorted(list(x)))
    )
    freq_itemsets = freq_itemsets.sort_values(
        by=["support", "length"], ascending=[False, True]
    ).reset_index(drop=True)

    # Generate association rules
    multi_itemsets = freq_itemsets[freq_itemsets["length"] >= 1]
    if len(freq_itemsets[freq_itemsets["length"] >= 2]) == 0:
        return freq_itemsets, pd.DataFrame()

    rules_df = association_rules(
        freq_itemsets,
        metric="confidence",
        min_threshold=min_confidence,
    )

    if rules_df.empty:
        return freq_itemsets, pd.DataFrame()

    rules_df["antecedents_str"] = rules_df["antecedents"].apply(
        lambda x: ", ".join(sorted(list(x)))
    )
    rules_df["consequents_str"] = rules_df["consequents"].apply(
        lambda x: ", ".join(sorted(list(x)))
    )
    rules_df["rule_str"] = (
        rules_df["antecedents_str"] + "  ➔  " + rules_df["consequents_str"]
    )

    # Clean infinite conviction for display/sorting
    rules_df["conviction_clean"] = rules_df["conviction"].replace([np.inf, -np.inf], 999.99)
    rules_df = rules_df.sort_values(
        by=["lift", "confidence", "support"], ascending=[False, False, False]
    ).reset_index(drop=True)

    return freq_itemsets, rules_df


class FPTreeNode:
    """Node for constructing an actual FP-Tree for visualization."""

    def __init__(self, name: str, count: int, parent: "FPTreeNode | None"):
        self.name = name
        self.count = count
        self.parent = parent
        self.children: Dict[str, "FPTreeNode"] = {}


def build_fp_tree_structure(
    basket_matrix: pd.DataFrame,
    min_support: float = 0.02,
    max_transactions: int | None = None,
) -> Tuple[FPTreeNode, pd.Series]:
    """
    Construct an FP-Tree from the boolean basket_matrix for visualization.
    Returns (root_node, item_counts_series).
    """
    root = FPTreeNode("Root", len(basket_matrix), None)
    if basket_matrix.empty:
        return root, pd.Series(dtype=int)

    n_tx = len(basket_matrix)
    min_count = max(1, int(np.ceil(min_support * n_tx)))
    item_counts = basket_matrix.sum(axis=0)
    freq_items = item_counts[item_counts >= min_count].sort_values(ascending=False)

    if freq_items.empty:
        return root, freq_items

    ordered_cols = list(freq_items.index)
    df_sub = basket_matrix[ordered_cols]
    if max_transactions:
        df_sub = df_sub.head(max_transactions)

    for _, row in df_sub.iterrows():
        tx_items = [col for col in ordered_cols if row[col]]
        if not tx_items:
            continue
        curr = root
        for item in tx_items:
            if item in curr.children:
                curr.children[item].count += 1
            else:
                curr.children[item] = FPTreeNode(item, 1, curr)
            curr = curr.children[item]

    return root, freq_items


def fp_tree_to_edges_and_nodes(
    root: FPTreeNode, max_depth: int = 4, min_node_count: int = 1
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Convert FPTreeNode hierarchy into flat node and edge lists for Plotly."""
    nodes = []
    edges = []
    counter = [0]

    def traverse(node: FPTreeNode, parent_id: str | None, depth: int):
        if depth > max_depth:
            return
        if node.name != "Root" and node.count < min_node_count:
            return
        node_id = f"n_{counter[0]}"
        counter[0] += 1
        nodes.append(
            {
                "id": node_id,
                "label": node.name,
                "count": node.count,
                "depth": depth,
            }
        )
        if parent_id is not None:
            edges.append({"source": parent_id, "target": node_id, "weight": node.count})

        # Sort children by count descending, limit branching for readability
        sorted_children = sorted(
            node.children.values(), key=lambda c: c.count, reverse=True
        )
        for child in sorted_children:
            traverse(child, node_id, depth + 1)

    traverse(root, None, 0)
    return nodes, edges


def generate_bundling_recommendations(
    rules_df: pd.DataFrame, df_items: pd.DataFrame, top_n: int = 15
) -> pd.DataFrame:
    """
    Create actionable menu bundling recommendations from association rules
    considering purchase frequency, lift, confidence, and promotion strategy.
    """
    if rules_df.empty:
        return pd.DataFrame()

    # Deduplicate symmetric pairs or keep strongest direction
    recs = rules_df.copy()
    recs["bundle_score"] = (
        0.40 * (recs["lift"] / recs["lift"].max() if recs["lift"].max() > 0 else 0)
        + 0.35 * recs["confidence"]
        + 0.25 * (recs["support"] / recs["support"].max() if recs["support"].max() > 0 else 0)
    )

    def suggest_strategy(row):
        if row["lift"] >= 2.0 and row["confidence"] >= 0.6:
            return "Paket Bundling Utama (Diskon 10-15%)"
        elif row["confidence"] >= 0.5:
            return "Cross-Selling Kasir & Menu Rekomendasi"
        elif row["support"] >= 0.05:
            return "Promo Combo Harian / Happy Hour"
        else:
            return "Upselling Terarah & Display Meja"

    recs["Strategi Promosi"] = recs.apply(suggest_strategy, axis=1)
    recs["Nama Paket"] = recs.apply(
        lambda r: f"Bundle: {r['antecedents_str']} + {r['consequents_str']}", axis=1
    )

    # Item frequency lookup
    if not df_items.empty:
        freq_map = df_items.groupby("Menu")["Qty"].sum().to_dict()
        recs["Total Qty Terjual (Antecedent)"] = recs["antecedents"].apply(
            lambda s: sum(freq_map.get(i, 0) for i in s)
        )
    else:
        recs["Total Qty Terjual (Antecedent)"] = 0

    recs = recs.sort_values(by="bundle_score", ascending=False).head(top_n).reset_index(drop=True)
    return recs
