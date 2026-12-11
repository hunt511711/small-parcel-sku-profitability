# Findings (synthetic data, 26 weeks)

- **34,061 parcel orders** across 1,451 SKUs brought in $2,439,303 of revenue and $300,622 of contribution after fulfillment.
- **515 SKUs lose money** when shipped by parcel, $78,242 in total.

## Why they lose money

| loss_driver                    |   skus | loss    |   orders |
|:-------------------------------|-------:|:--------|---------:|
| Box too big for the item       |    245 | $43,880 |     3051 |
| Bulky, light item (dim weight) |    220 | $32,867 |     1615 |
| Order value too small          |     34 | $740    |       64 |
| Thin product margin            |      9 | $612    |      466 |
| Oversize handling charge       |      7 | $142    |       13 |

## What fixing it is worth

| Action | SKUs | Contribution gained |
|---|---:|---:|
| Right-size cartons for SKUs packed in oversized boxes | 245 | $47,713 |
| Sell small-ticket losers in packs of 3 | 34 | $107 |
| Move oversize SKUs from parcel to route trucks | 7 | $747 |
| Freight surcharge on bulky, light items (median 31% of price) | 220 | $32,867 |

## Biggest individual losers

| sku      | category       |   orders | avg_ticket   | parcel_pct_of_revenue   | contribution   | loss_driver                    |
|:---------|:---------------|---------:|:-------------|:------------------------|:---------------|:-------------------------------|
| SKU01222 | Lawn & Garden  |      139 | $77.98       | 69%                     | $-3,762        | Box too big for the item       |
| SKU01073 | Hand Tools     |      158 | $60.79       | 63%                     | $-2,928        | Box too big for the item       |
| SKU01044 | Hand Tools     |      154 | $73.78       | 51%                     | $-2,716        | Box too big for the item       |
| SKU01260 | Lawn & Garden  |       41 | $63.32       | 121%                    | $-2,470        | Box too big for the item       |
| SKU00727 | Plumbing       |      104 | $66.39       | 51%                     | $-1,834        | Bulky, light item (dim weight) |
| SKU01259 | Lawn & Garden  |       39 | $133.48      | 56%                     | $-1,494        | Box too big for the item       |
| SKU01163 | Lawn & Garden  |       24 | $89.05       | 91%                     | $-1,435        | Box too big for the item       |
| SKU01309 | Lawn & Garden  |       21 | $58.69       | 127%                    | $-1,211        | Box too big for the item       |
| SKU01125 | Hand Tools     |       47 | $72.44       | 54%                     | $-1,012        | Box too big for the item       |
| SKU01571 | Storage        |       21 | $68.42       | 96%                     | $-896          | Bulky, light item (dim weight) |
| SKU01493 | Outdoor Living |       21 | $115.32      | 67%                     | $-847          | Bulky, light item (dim weight) |
| SKU00769 | Plumbing       |      147 | $67.68       | 33%                     | $-797          | Bulky, light item (dim weight) |
| SKU01201 | Lawn & Garden  |       13 | $61.77       | 127%                    | $-796          | Box too big for the item       |
| SKU01193 | Lawn & Garden  |       14 | $75.81       | 101%                    | $-787          | Box too big for the item       |
| SKU01324 | Housewares     |       19 | $62.73       | 91%                     | $-739          | Bulky, light item (dim weight) |
