# Why do online shoppers leave bad reviews? Customer review insights for an e-commerce marketplace

> Analysed **99,000 customer reviews** from Olist, Brazil's largest department-store marketplace, linked to orders, deliveries and products. **Late delivery is the single biggest driver of negative reviews:** late orders get **6.6x** more 1–2 star reviews than on-time orders, and the 9.5% of orders that arrived late or never arrived produce **43% of all negative reviews.**

![Delay vs negative reviews](reports/figures/delay_vs_negative.png)

## The business question
An online marketplace sees 15% of its reviews come in at 1–2 stars. Management wants to know:
1. **What is driving the bad reviews?** Product quality, sellers, or logistics?
2. **What are unhappy customers actually saying?**
3. **Where should we act first** (which states, categories, sellers)?

## The data
- **Source:** [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0
- **Scope:** ~99,000 orders and reviews, Sept 2016 to Oct 2018, 7 linked tables (reviews, orders, items, products, customers, sellers, category names)
- **Text:** 43% of reviews include a written comment (in Portuguese)

## Approach
1. **Join** reviews to orders, delivery dates, products, customers and sellers ([`src/pipeline.py`](src/pipeline.py)).
2. **Measure delivery performance:** days to deliver and days late against the promised date.
3. **Classify review sentiment** from the star score (1–2 negative, 3 neutral, 4–5 positive).
4. **Tag complaint themes in the text** with Portuguese keyword rules for 8 themes (not received, late, wrong item, missing items, damaged, poor quality, seller communication, refund), checked against samples of real comments.
5. **Export tidy tables for Power BI** and build an interactive dashboard ([build guide](docs/03_powerbi_build_guide.md)).

## Key findings
| | On time | Late | Never delivered |
|---|---|---|---|
| Orders | 89,736 | 6,512 | 2,925 |
| Average score | **4.28** | 2.25 | 1.74 |
| % negative reviews | **9.5%** | 62.9% | 78.3% |

- **Every extra day late costs goodwill.** Negative reviews go from 13% for on-the-day delivery to 32% at 1–3 days late, 68% at 4–7 days, and about 80% beyond a week.
- **Monthly negative-review rate tracks the late-delivery rate closely** (correlation 0.85). The spikes in Nov 2017 (Black Friday) and Feb–Mar 2018 are both delivery spikes.
- **"I haven't received it" is the #1 complaint**, in a third of negative comments. Delivery problems overall appear in 39%.
- **Seller silence makes it worse:** 12% of negative comments complain that the seller didn't respond.
- **Orders split across two sellers average 2.86 stars vs 4.11** for single-seller orders, likely because items arrive separately or not at all.
- **Late deliveries are concentrated in the north-east and Rio de Janeiro** (CE 13%, BA 12%, RJ 12% late vs SP 4%), and those states have the lowest scores.

![Complaint themes](reports/figures/complaint_themes.png)
![Monthly trend](reports/figures/monthly_trend.png)

## Recommendations
1. **Fix delivery promises before anything else.** Pad estimated dates in high-risk states (CE, BA, RJ) and peak periods; an honest later date scores better than a missed one.
2. **Proactively message customers when an order is at risk of being late**, before they write the review.
3. **Set a seller response-time target** and flag sellers with repeated "no response" complaints.
4. **Ship multi-seller orders together or warn the customer** that items arrive separately.
5. **Track % negative and % late weekly** on the dashboard, by state and category.

## Dashboard
Built in Power BI from the tables in `data/processed/` following [the build guide](docs/03_powerbi_build_guide.md): Overview, Why customers are unhappy, and Where to act.

<!-- Add screenshot: reports/figures/dashboard.png -->

## Limitations and next steps
- Theme tagging uses keyword rules: fast and transparent, but it misses paraphrases (about 30% of negative comments match no theme). **Next upgrade: label comments with an LLM or a fine-tuned multilingual BERT** for higher recall.
- Sentiment comes from star ratings; text sentiment could catch 4-star reviews with complaints.
- Correlation is not causation, though the delay-to-score pattern is strong and consistent.

## Tools
Python (pandas, matplotlib) · regex text mining · Power BI (DAX, Power Query)

## How to run
```bash
pip install pandas matplotlib
python src/download_data.py   # downloads the raw Olist tables
python src/pipeline.py        # builds data/processed/*.csv
python src/make_figures.py    # README charts
```
Then open Power BI Desktop and follow [`docs/03_powerbi_build_guide.md`](docs/03_powerbi_build_guide.md).

## Contact
**Sivam Nachiappan** · [LinkedIn](https://www.linkedin.com/in/sivamnachiappan/) · sivamn256@gmail.com
