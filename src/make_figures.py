"""Preview charts for the README (the full interactive version is the Power BI dashboard)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "reports" / "figures"
THEMES = ["Not received", "Late delivery", "Wrong item", "Missing items", "Damaged / defective",
          "Poor quality", "Seller communication", "Refund / cancellation"]
BLUE, RED, GREY = "#2b6cb0", "#c53030", "#a0aec0"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(ROOT / "data" / "processed" / "reviews_enriched.csv")
    neg_rate = lambda s: (s == "Negative").mean() * 100

    # 1. Delay vs negative reviews
    dl = d[d.delivery_status != "Not delivered"].copy()
    labels = ["10+ days\nearly", "1-9 days\nearly", "On the\nday", "1-3 days\nlate", "4-7 days\nlate", "8-14 days\nlate", "15+ days\nlate"]
    dl["bucket"] = pd.cut(dl.delay_days, [-999, -10, -1, 0, 3, 7, 14, 999], labels=labels)
    g = dl.groupby("bucket", observed=True).sentiment.agg(neg_rate)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(g.index.astype(str), g.values, color=[BLUE] * 3 + [RED] * 4)
    for i, v in enumerate(g.values):
        ax.text(i, v + 1.5, f"{v:.0f}%", ha="center")
    ax.set_ylabel("% of reviews that are negative (1-2 stars)")
    ax.set_title("Negative reviews climb steeply with every extra day of delay")
    plt.tight_layout(); plt.savefig(FIG / "delay_vs_negative.png", dpi=130); plt.close()

    # 2. Complaint themes among negative reviews with comments
    neg = d[(d.sentiment == "Negative") & (d.has_comment == 1)]
    t = (neg[THEMES].mean() * 100).sort_values()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.barh(t.index, t.values, color=[RED if x in ("Not received", "Late delivery") else BLUE for x in t.index])
    for i, v in enumerate(t.values):
        ax.text(v + 0.5, i, f"{v:.0f}%", va="center")
    ax.set_xlabel(f"% of negative reviews with a comment (n={len(neg):,}) mentioning the theme")
    ax.set_title("What unhappy customers complain about")
    plt.tight_layout(); plt.savefig(FIG / "complaint_themes.png", dpi=130); plt.close()

    # 3. Monthly volume and negative share
    m = d[(d.purchase_month >= "2017-01") & (d.purchase_month <= "2018-08")].groupby("purchase_month").agg(
        reviews=("review_id", "size"), neg=("sentiment", neg_rate), late=("delivery_status", lambda s: (s == "Late").mean() * 100))
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(m.index, m.reviews, color=GREY, label="Reviews")
    ax.set_ylabel("Reviews per month"); ax.tick_params(axis="x", rotation=60)
    ax2 = ax.twinx(); ax2.spines["right"].set_visible(True)
    ax2.plot(m.index, m.neg, color=RED, marker="o", label="% negative")
    ax2.plot(m.index, m.late, color=BLUE, marker="s", label="% late deliveries")
    ax2.set_ylabel("%"); ax2.legend(loc="upper left")
    ax.set_title("Negative reviews rise and fall with late deliveries")
    plt.tight_layout(); plt.savefig(FIG / "monthly_trend.png", dpi=130); plt.close()
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
