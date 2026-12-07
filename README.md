# Retail Store Replenishment Network

When a distribution centre (DC) cannot meet every store's request, who goes without? A day-by-day simulation of one DC feeding eight stores through a supplier disruption, comparing three allocation rules on identical invented demand.

All data is generated (`src/network.py`, fixed seed): 8 stores of different sizes, 30 SKUs, 26 weeks. No real retailer is represented.

## The business problem

Stores replenish from a DC on a short cycle. Normally the DC covers every request. During a supplier delay it does not, and the allocation rule quietly decides which stores run out. A rule that looks sensible (serve requests in order) can leave some stores far worse off than others, even when total sales barely change.

## Approach

- **Store policy.** Each store reorders daily when stock plus stock in transit falls below its need for the next 4 days, up to 9 days of demand. Transit from the DC is 2 days.
- **DC policy.** Reorders from the supplier at a fixed review point. Supplier lead time is 10 days, and triples for orders placed in days 50 to 89 (the disruption).
- **Demand.** Poisson per store, SKU and day, with a weekday pattern. Every rule faces exactly the same customers (same seed).
- **Three allocation rules** when the DC is short (`allocate` in `src/network.py`):
  - first come: stores served in fixed order until stock runs out;
  - fair share: every store gets the same proportion of what it asked for;
  - neediest first: lowest days of cover served first.
- **Measures.** Overall fill rate, worst store's fill rate, spread between best and worst store, store stockout days.
- **Transfers.** A rule that moves stock from stores holding surplus to stores about to run out, never taking a donor below its target.

## Run it

Python 3.9+, standard library only.

```
python3 run.py                                 # prints results, writes output/report.html
python3 -B -m unittest discover -s tests -q    # 11 tests
```

## What the sample run shows

| Rule | Overall fill | Worst store | Spread |
|---|---|---|---|
| first come | 88.6% | 81.7% | 10.1 pts |
| fair share | 89.2% | 88.4% | 1.3 pts |
| neediest first | 88.7% | 85.0% | 5.9 pts |

- Overall fill barely moves between rules. The difference is who bears the shortage: first come hits the last stores in line hardest.
- Fair share is the most even here. Neediest first helps the stores about to run out, but can starve stores that were simply later in the queue.
- Rebalancing between stores is a minor lever in this setup (a handful of moves, a few dozen units), because stores on order-up-to replenishment hold little surplus.

These numbers come from invented data and settings. They show how to test an allocation rule, not which rule is best in a real network.

## Limits

- One DC, one disruption pattern, no capacity or transport cost, no substitution between SKUs.
- Lost sales are not recovered or backordered.
- Rules are simple and untuned. Real networks weigh margin, store type and promotions.
- Tests cover the allocation maths, transfer rules, determinism and the fairness comparison on this scenario; they do not validate the model against any real operation.
