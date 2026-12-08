# Power BI build guide (about 2 hours)

Build the dashboard in Power BI Desktop from the three tables in `data/processed/`.

## 1. Load the data
Home → Get data → Text/CSV, and load each file:
- `reviews_enriched.csv`: one row per review, with order, delivery, category and complaint-theme columns
- `review_themes.csv`: one row per review per complaint theme (for theme charts)
- `order_items.csv`: one row per item sold, with seller and category

In Power Query, check the types: dates as **Date/Time**, `review_score`, `delay_days`, `delivery_days` as **Whole number**, `order_value` and `freight_value` as **Decimal**. Close & Apply.

## 2. Relationships (Model view)
- `review_themes[review_id]` → `reviews_enriched[review_id]`: many-to-one, single direction.
- `order_items[order_id]` ↔ `reviews_enriched[order_id]`: many-to-many (a few orders have two reviews), filter direction `reviews_enriched` filters `order_items`.

Add a date table (Modeling → New table):
```DAX
Calendar = ADDCOLUMNS(CALENDAR(DATE(2016,9,1), DATE(2018,10,31)),
    "Year", YEAR([Date]), "Month", FORMAT([Date], "yyyy-mm"), "Month Name", FORMAT([Date], "mmm yyyy"))
```
Relate `Calendar[Date]` → a new column `reviews_enriched[purchase_day] = DATEVALUE(reviews_enriched[purchase_date])`.

## 3. Measures (create in `reviews_enriched`)
```DAX
Reviews = COUNTROWS(reviews_enriched)
Avg Score = AVERAGE(reviews_enriched[review_score])
Negative Reviews = CALCULATE([Reviews], reviews_enriched[sentiment] = "Negative")
% Negative = DIVIDE([Negative Reviews], [Reviews])
% Positive = DIVIDE(CALCULATE([Reviews], reviews_enriched[sentiment] = "Positive"), [Reviews])
Late Orders = CALCULATE([Reviews], reviews_enriched[delivery_status] = "Late")
% Late = DIVIDE([Late Orders], [Reviews])
% Negative When Late = CALCULATE([% Negative], reviews_enriched[delivery_status] = "Late")
% Negative When On Time = CALCULATE([% Negative], reviews_enriched[delivery_status] = "On time")
Avg Delivery Days = AVERAGE(reviews_enriched[delivery_days])
Revenue = SUM(reviews_enriched[order_value])
Revenue at Risk = CALCULATE([Revenue], reviews_enriched[sentiment] = "Negative")
Theme Mentions = COUNTROWS(review_themes)
% of Negative Comments = DIVIDE([Theme Mentions],
    CALCULATE([Reviews], reviews_enriched[sentiment] = "Negative", reviews_enriched[has_comment] = 1, ALL(review_themes)))
```
Format the `%` measures as Percentage with 1 decimal.

Add a delay bucket column for the key chart:
```DAX
Delay Bucket = SWITCH(TRUE(),
    ISBLANK(reviews_enriched[delay_days]), "Not delivered",
    reviews_enriched[delay_days] <= -10, "1. 10+ days early",
    reviews_enriched[delay_days] < 0, "2. 1-9 days early",
    reviews_enriched[delay_days] = 0, "3. On the day",
    reviews_enriched[delay_days] <= 3, "4. 1-3 days late",
    reviews_enriched[delay_days] <= 7, "5. 4-7 days late",
    reviews_enriched[delay_days] <= 14, "6. 8-14 days late",
    "7. 15+ days late")
```

## 4. Pages
**Page 1: Overview**
- KPI cards: Reviews, Avg Score, % Negative, % Late, Revenue at Risk
- Line chart: `Calendar[Month]` × `% Negative` and `% Late`
- Column chart: `review_score` × Reviews
- Slicers: Year, `main_category`, `customer_state`

**Page 2: Why customers are unhappy**
- Column chart: `Delay Bucket` × `% Negative` (the headline chart)
- Bar chart: `review_themes[theme]` × `% of Negative Comments`
- Table: `comment`, `review_score`, `primary_theme`, `main_category` filtered to Negative (so a manager can read real examples)
- Card pair: `% Negative When Late` vs `% Negative When On Time`

**Page 3: Where to act**
- Filled map or bar: `customer_state` × `% Late` and `% Negative`
- Bar: `main_category` × `% Negative` (filter categories with Reviews > 500)
- Bar: `order_items[seller_state]` × Reviews
- Matrix: `main_category` rows, `primary_theme` columns, `% Negative`

## 5. Finish
- Use one colour for good (blue) and one for bad (red) everywhere.
- Title every chart with the insight, not the metric ("Late orders get 6x more negative reviews").
- Save as `dashboards/review_insights.pbix`, then File → Export → PDF and take a screenshot to `reports/figures/dashboard.png` for the README.
