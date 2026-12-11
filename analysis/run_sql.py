"""Run sql/sku_profitability.sql with DuckDB against output/order_costs.csv and print each result."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect()
con.execute(f"CREATE VIEW order_costs AS SELECT * FROM read_csv_auto('{ROOT / 'output' / 'order_costs.csv'}')")
text = "\n".join(ln for ln in (ROOT / "sql" / "sku_profitability.sql").read_text().splitlines() if not ln.lstrip().startswith("--"))
for stmt in (s.strip() for s in text.split(";") if s.strip()):
    print(con.execute(stmt).df().head(12).to_string(index=False), "\n")
