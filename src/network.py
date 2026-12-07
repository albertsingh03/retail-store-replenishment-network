"""Distribution centre (DC) to store replenishment, simulated day by day on invented data.

One DC supplies 8 stores for 30 SKUs. A supplier disruption makes DC stock short for a few weeks.
When the DC cannot meet every store's request, the allocation rule decides who goes without."""
import math, random
from collections import defaultdict

N_STORES, N_SKUS, DAYS = 8, 30, 182
TRANSIT = 2                      # days from DC to store
SUPPLIER_LEAD = 10               # days from supplier to DC
DISRUPTION = range(50, 90)      # days when supplier lead time doubles (orders placed in this window)
SNAPSHOT_DAY = 95                # when store stock is inspected for transfers
WEEKDAY = [0.8, 0.8, 0.9, 1.0, 1.2, 1.4, 0.9]


def make_world(seed=17):
    rng = random.Random(seed)
    store_size = [rng.choice([0.5, 0.8, 1.0, 1.4, 2.0]) for _ in range(N_STORES)]
    base = [rng.choice([1.5, 3, 6, 12]) for _ in range(N_SKUS)]
    rate = [[base[k] * store_size[s] for k in range(N_SKUS)] for s in range(N_STORES)]
    return {"rate": rate, "unit_cost": [round(rng.uniform(3, 60), 2) for _ in range(N_SKUS)]}


def poisson(rng, lam):
    if lam > 30:
        return max(0, round(rng.gauss(lam, math.sqrt(lam))))
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def allocate(rule, available, requests, cover):
    """requests: {store: units}; cover: {store: days of cover incl. in transit}. Returns {store: units shipped}."""
    total = sum(requests.values())
    if total <= available:
        return dict(requests)
    out = {s: 0 for s in requests}
    if rule == "fair share":
        for s, r in requests.items():
            out[s] = int(available * r / total)
        left = available - sum(out.values())
        for s in sorted(requests, key=lambda s: -(requests[s] - out[s])):
            if left <= 0:
                break
            if out[s] < requests[s]:
                out[s] += 1; left -= 1
        return out
    order = sorted(requests) if rule == "first come" else sorted(requests, key=lambda s: (cover[s], s))
    for s in order:                                   # "neediest first": lowest days of cover served first
        give = min(requests[s], available)
        out[s] = give; available -= give
    return out


def simulate(world, rule, seed=99):
    rng = random.Random(seed)                         # same demand for every rule
    rate = world["rate"]
    S = {(s, k): rate[s][k] * (TRANSIT + 7) for s in range(N_STORES) for k in range(N_SKUS)}
    store = {(s, k): int(S[(s, k)]) for s in range(N_STORES) for k in range(N_SKUS)}
    transit = defaultdict(list)                       # (s,k) -> [(arrival, qty)]
    dc_rate = [sum(rate[s][k] for s in range(N_STORES)) for k in range(N_SKUS)]
    dc = [int(dc_rate[k] * (SUPPLIER_LEAD + 7)) for k in range(N_SKUS)]
    dc_pipe = [[] for _ in range(N_SKUS)]
    demand = defaultdict(int); served = defaultdict(int); so_days = defaultdict(int)
    dc_stock_sum = 0
    snap = {}
    for day in range(DAYS):
        for k in range(N_SKUS):
            arr = [p for p in dc_pipe[k] if p[0] <= day]
            dc_pipe[k] = [p for p in dc_pipe[k] if p[0] > day]
            dc[k] += sum(q for _, q in arr)
        for key, lst in transit.items():
            arr = [p for p in lst if p[0] <= day]
            if arr:
                store[key] += sum(q for _, q in arr)
                transit[key] = [p for p in lst if p[0] > day]
        for s in range(N_STORES):
            for k in range(N_SKUS):
                d = poisson(rng, rate[s][k] * WEEKDAY[day % 7])
                take = min(store[(s, k)], d)
                store[(s, k)] -= take
                demand[s] += d; served[s] += take
                so_days[s] += 1 if take < d else 0
        for k in range(N_SKUS):
            req, cover = {}, {}
            for s in range(N_STORES):
                pos = store[(s, k)] + sum(q for _, q in transit[(s, k)])
                cover[s] = pos / rate[s][k]
                if pos <= rate[s][k] * (TRANSIT + 2):
                    req[s] = int(S[(s, k)] - pos)
            if req:
                ship = allocate(rule, dc[k], req, cover)
                for s, q in ship.items():
                    if q > 0:
                        transit[(s, k)].append((day + TRANSIT, q)); dc[k] -= q
            pos_dc = dc[k] + sum(q for _, q in dc_pipe[k])
            if pos_dc <= dc_rate[k] * (SUPPLIER_LEAD + 2):
                lt = SUPPLIER_LEAD * (3 if day in DISRUPTION else 1)
                dc_pipe[k].append((day + lt, int(dc_rate[k] * (SUPPLIER_LEAD + 7) - pos_dc)))
            dc_stock_sum += dc[k] * world["unit_cost"][k]
        if day == SNAPSHOT_DAY:
            snap = dict(store)
    fills = [served[s] / demand[s] for s in range(N_STORES)]
    return {"rule": rule, "fill_overall": sum(served.values()) / sum(demand.values()),
            "fill_by_store": fills, "fill_worst": min(fills), "fill_spread": max(fills) - min(fills),
            "stockout_store_days": sum(so_days.values()), "avg_dc_value": dc_stock_sum / DAYS,
            "store_snapshot": snap}


def suggest_transfers(store_stock, rate, hi_days=21, lo_days=3, target_days=10):
    """Per SKU: stores above `hi_days` of cover can donate down to `target_days`; stores below `lo_days` receive up to `target_days`.
    Donors never give below `target_days`; each unit moves at most once."""
    moves = []
    skus = {k for (_, k) in store_stock}
    for k in sorted(skus):
        donors = {s: store_stock[(s, k)] - rate[s][k] * target_days for s in range(N_STORES)
                  if store_stock[(s, k)] > rate[s][k] * hi_days}
        needs = {s: rate[s][k] * target_days - store_stock[(s, k)] for s in range(N_STORES)
                 if store_stock[(s, k)] < rate[s][k] * lo_days}
        for r in sorted(needs, key=lambda s: -needs[s]):
            for dnr in sorted(donors, key=lambda s: -donors[s]):
                q = int(min(needs[r], donors[dnr]))
                if q > 0:
                    moves.append({"sku": k, "from": dnr, "to": r, "qty": q})
                    needs[r] -= q; donors[dnr] -= q
                if needs[r] < 1:
                    break
    return moves
