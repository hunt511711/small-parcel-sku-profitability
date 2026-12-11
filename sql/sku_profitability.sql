-- Parcel profitability queries over output/order_costs.csv (one row per costed order).
-- Written for DuckDB; the window functions and CTEs port to SQL Server or Fabric Warehouse.

-- Q1. SKU league table: rank SKUs by contribution and keep the 25 worst
WITH sku AS (
    SELECT sku, category,
           COUNT(*)                       AS orders,
           SUM(revenue)                   AS revenue,
           SUM(parcel_total)              AS parcel_cost,
           SUM(contribution)              AS contribution,
           AVG(CASE WHEN contribution < 0 THEN 1.0 ELSE 0 END) AS share_orders_losing
    FROM order_costs
    GROUP BY sku, category
)
SELECT RANK() OVER (ORDER BY contribution)              AS loss_rank,
       sku, category, orders,
       ROUND(revenue, 0)                                AS revenue,
       ROUND(parcel_cost / revenue, 3)                  AS parcel_pct_of_revenue,
       ROUND(contribution, 0)                           AS contribution,
       ROUND(share_orders_losing, 2)                    AS share_orders_losing
FROM sku
QUALIFY loss_rank <= 25
ORDER BY loss_rank;

-- Q2. Category view: where parcel freight eats the margin
SELECT category,
       COUNT(*)                                          AS orders,
       ROUND(SUM(revenue) / COUNT(*), 2)                 AS avg_ticket,
       ROUND(SUM(parcel_total) / SUM(revenue), 3)        AS freight_pct,
       ROUND(AVG(CASE WHEN parcel_dim_driven THEN 1.0 ELSE 0 END), 2) AS dim_driven_share,
       ROUND(SUM(contribution) / SUM(revenue), 3)        AS contribution_pct
FROM order_costs
GROUP BY category
ORDER BY contribution_pct;

-- Q3. Break-even ticket by zone: the smallest order value that covers fulfillment at the median margin
WITH z AS (
    SELECT zone,
           MEDIAN(fulfillment_cost)                              AS median_fulfillment,
           SUM(revenue - product_cost) / SUM(revenue)            AS gross_margin
    FROM order_costs
    GROUP BY zone
)
SELECT zone,
       ROUND(median_fulfillment, 2)                     AS median_fulfillment_cost,
       ROUND(gross_margin, 3)                           AS gross_margin,
       ROUND(median_fulfillment / gross_margin, 2)      AS break_even_order_value
FROM z
ORDER BY zone;

-- Q4. Carton mix: how much of the box volume is air
SELECT box_code,
       COUNT(*)                                         AS parcels,
       ROUND(MEDIAN(void_ratio), 2)                     AS median_box_to_product_volume,
       ROUND(AVG(dim_excess_lb), 2)                     AS avg_lb_billed_for_air
FROM order_costs
GROUP BY box_code
ORDER BY parcels DESC;
