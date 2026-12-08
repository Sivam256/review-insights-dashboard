"""Customer review insights pipeline (Olist e-commerce).

Reads the raw Olist tables, joins reviews to orders, delivery, products and
customers, tags complaint themes in the review text, and writes tidy tables
ready for Power BI to data/processed/.
"""
from pathlib import Path
import re
import unicodedata

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"

# Complaint themes: Portuguese keyword patterns (accents removed, lower case).
THEMES = {
    "Not received": r"nao (?:recebi|chegou|foi entregue|entregue|recebemos)|ainda nao|aguardando|nunca chegou|nao veio",
    "Late delivery": r"atras|fora do prazo|demor|passou do prazo|prazo (?:de entrega )?(?:nao|ja)",
    "Wrong item": r"errad|diferente|outro produto|nao (?:era|e) o (?:que|produto)|trocad|nao corresponde",
    "Missing items": r"falt|veio (?:apenas|so|somente)|so veio|somente (?:um|uma|1)|incomplet|metade|apenas (?:um|uma|1) ",
    "Damaged / defective": r"quebrad|defeit|danificad|amassad|nao funciona|parou de funcionar|estragad|rachad|avariad|rasgad",
    "Poor quality": r"qualidade|fragil|vagabund|frac[oa]\b|material ruim|produto ruim",
    "Seller communication": r"resposta|retorno|contato|nao respond|atendimento|\bsac\b|ninguem|descaso",
    "Refund / cancellation": r"reembols|devolu|estorn|cancel|dinheiro de volta|ressarc",
}
PRAISE = r"recomendo|otim|excelente|perfeit|antes do prazo|rapid|bem embalad|adorei|amei|super"


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def to_dt(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, format="mixed", errors="coerce")


def load():
    r = pd.read_csv(RAW / "olist_order_reviews_dataset.csv")
    o = pd.read_csv(RAW / "olist_orders_dataset.csv")
    it = pd.read_csv(RAW / "olist_order_items_dataset.csv")
    p = pd.read_csv(RAW / "olist_products_dataset.csv")
    c = pd.read_csv(RAW / "olist_customers_dataset.csv")
    s = pd.read_csv(RAW / "olist_sellers_dataset.csv")
    # this mirror wraps each line of the translation file in quotes, so parse it by hand
    lines = (RAW / "product_category_name_translation.csv").read_text(encoding="utf-8-sig").splitlines()
    t = pd.DataFrame([l.strip().strip('"').split(",") for l in lines[1:] if l.strip()],
                     columns=["product_category_name", "product_category_name_english"])
    return r, o, it, p, c, s, t


def build():
    r, o, it, p, c, s, t = load()

    # ---- order items with English category and seller state
    p = p.merge(t, on="product_category_name", how="left")
    p["category"] = (p.product_category_name_english.fillna(p.product_category_name).fillna("Uncategorised")
                     .str.replace("_", " ").str.title())
    items = (it.merge(p[["product_id", "category"]], on="product_id", how="left")
               .merge(s[["seller_id", "seller_state"]], on="seller_id", how="left"))
    items = items[["order_id", "order_item_id", "product_id", "seller_id", "seller_state", "category", "price", "freight_value"]]

    # main category per order = category with the highest spend
    main_cat = (items.groupby(["order_id", "category"]).price.sum().reset_index()
                     .sort_values("price", ascending=False).drop_duplicates("order_id")[["order_id", "category"]])
    order_agg = items.groupby("order_id").agg(order_value=("price", "sum"), freight_value=("freight_value", "sum"),
                                              n_items=("order_item_id", "count"), n_sellers=("seller_id", "nunique"))

    # ---- orders and delivery performance
    for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
        o[col] = to_dt(o[col])
    o["delivery_days"] = (o.order_delivered_customer_date - o.order_purchase_timestamp).dt.days
    o["delay_days"] = (o.order_delivered_customer_date.dt.normalize() - o.order_estimated_delivery_date.dt.normalize()).dt.days
    o["delivery_status"] = np.select(
        [o.order_delivered_customer_date.isna(), o.delay_days > 0], ["Not delivered", "Late"], "On time")
    o = o.merge(c[["customer_id", "customer_unique_id", "customer_state"]], on="customer_id", how="left")

    # ---- reviews
    r = r.drop_duplicates("review_id")
    r["review_date"] = to_dt(r.review_creation_date)
    text = (r.review_comment_title.fillna("") + " " + r.review_comment_message.fillna("")).str.strip()
    r["comment"] = text.str.replace(r"\s+", " ", regex=True)
    r["has_comment"] = (r.comment != "").astype(int)
    r["sentiment"] = pd.cut(r.review_score, [0, 2, 3, 5], labels=["Negative", "Neutral", "Positive"]).astype(str)
    norm = r.comment.map(strip_accents)
    for name, pat in THEMES.items():
        r[name] = norm.str.contains(pat, regex=True).astype(int)
    r["Praise"] = norm.str.contains(PRAISE, regex=True).astype(int)
    theme_cols = list(THEMES)
    # Primary theme: first matching theme, in priority order, for negative/neutral comments
    r["primary_theme"] = "No comment"
    has = r.has_comment == 1
    r.loc[has, "primary_theme"] = "Other"
    for name in reversed(theme_cols):
        r.loc[has & (r[name] == 1), "primary_theme"] = name
    r.loc[has & (r[theme_cols].sum(axis=1) == 0) & (r.Praise == 1), "primary_theme"] = "Praise"

    df = (r.merge(o[["order_id", "order_status", "order_purchase_timestamp", "order_delivered_customer_date",
                     "order_estimated_delivery_date", "delivery_days", "delay_days", "delivery_status", "customer_state"]],
                  on="order_id", how="left")
            .merge(order_agg, on="order_id", how="left")
            .merge(main_cat.rename(columns={"category": "main_category"}), on="order_id", how="left"))
    df["main_category"] = df.main_category.fillna("No item data")
    df["purchase_month"] = df.order_purchase_timestamp.dt.to_period("M").astype(str)
    keep = ["review_id", "order_id", "review_score", "sentiment", "has_comment", "primary_theme", *theme_cols, "Praise",
            "review_date", "order_purchase_timestamp", "purchase_month", "order_status", "order_delivered_customer_date",
            "order_estimated_delivery_date", "delivery_days", "delay_days", "delivery_status", "customer_state",
            "main_category", "order_value", "freight_value", "n_items", "n_sellers", "comment"]
    df = df[keep].rename(columns={"order_purchase_timestamp": "purchase_date", "order_delivered_customer_date": "delivered_date",
                                  "order_estimated_delivery_date": "estimated_date"})
    themes_long = (df[["review_id", *theme_cols]].melt("review_id", var_name="theme", value_name="flag")
                     .query("flag == 1").drop(columns="flag"))
    return df, items, themes_long


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df, items, themes_long = build()
    df.to_csv(OUT / "reviews_enriched.csv", index=False)
    items.to_csv(OUT / "order_items.csv", index=False)
    themes_long.to_csv(OUT / "review_themes.csv", index=False)
    print(f"reviews: {len(df):,}  items: {len(items):,}  theme tags: {len(themes_long):,}")


if __name__ == "__main__":
    main()
