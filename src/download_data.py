"""Download the Olist Brazilian E-Commerce dataset (public, CC BY-NC-SA 4.0).

Original source: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
This script pulls a public GitHub mirror so the project runs without a Kaggle login.
"""
from pathlib import Path
import urllib.request

MIRROR = "https://media.githubusercontent.com/media/cmhume/eCommerce_Business_Trends/main/Resources/Data_Raw/"
FILES = [
    "olist_order_reviews_dataset.csv", "olist_orders_dataset.csv", "olist_order_items_dataset.csv",
    "olist_products_dataset.csv", "olist_customers_dataset.csv", "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        if not (RAW / f).exists():
            print("downloading", f)
            urllib.request.urlretrieve(MIRROR + f, RAW / f)
    print("done")
