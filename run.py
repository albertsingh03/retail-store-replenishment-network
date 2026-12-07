import sys
sys.path.insert(0, "src")
from pathlib import Path
import html
from network import make_world, simulate, suggest_transfers, N_STORES

w = make_world()
res = [simulate(w, r) for r in ("first come", "fair share", "neediest first")]
for r in res:
    print(f"{r['rule']:15s} fill {r['fill_overall']:.3f} worst store {r['fill_worst']:.3f} spread {r['fill_spread']:.3f} stockout store-days {r['stockout_store_days']} dc value {r['avg_dc_value']:.0f}")
moves = suggest_transfers(res[0]["store_snapshot"], w["rate"], hi_days=7, lo_days=1, target_days=4)
print("transfers suggested on day 95 (first come):", len(moves))
Path("output").mkdir(exist_ok=True)
rows = "".join(f"<tr><td>{r['rule']}</td><td>{r['fill_overall']:.1%}</td><td>{r['fill_worst']:.1%}</td><td>{r['fill_spread']*100:.1f} pts</td><td>{r['stockout_store_days']:,}</td></tr>" for r in res)
Path("output/report.html").write_text(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Store replenishment (synthetic)</title><style>body{{font:15px system-ui;max-width:900px;margin:24px auto;padding:0 16px;color:#1b1f24}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #ddd;padding:6px;text-align:left}}.n{{color:#555;font-size:13px}}</style>
<h1>DC to store allocation under a supply disruption</h1>
<p class=n>Invented network: 1 DC, {N_STORES} stores, 30 SKUs, 26 weeks. Supplier lead time triples for orders placed in days 50 to 89. Identical demand in every run.</p>
<table><tr><th>Allocation rule when DC is short</th><th>Overall fill</th><th>Worst store fill</th><th>Store spread</th><th>Store stockout days</th></tr>{rows}</table>
<p>On day 95, just after the disruption (first-come run), the transfer rule suggests {len(moves)} store-to-store moves (donors above 7 days of cover keep 4; receivers below 1 day are topped up to 4). That is {sum(m['qty'] for m in moves)} units in total: with order-up-to replenishment, stores hold little surplus, so rebalancing is a minor lever next to the allocation rule.</p>
<p class=n>Limits: invented demand and costs, one DC, no capacity limits, no transport cost, rules are simple and untuned.</p>""")
