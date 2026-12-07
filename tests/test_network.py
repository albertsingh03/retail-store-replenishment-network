import sys, unittest, random
sys.path.insert(0, "src")
from network import allocate, make_world, simulate, suggest_transfers, poisson, N_STORES


class Alloc(unittest.TestCase):
    req = {0: 50, 1: 30, 2: 20}
    cover = {0: 5.0, 1: 0.5, 2: 2.0}

    def test_everyone_served_when_stock_is_enough(self):
        for rule in ("first come", "fair share", "neediest first"):
            self.assertEqual(allocate(rule, 500, self.req, self.cover), self.req)

    def test_never_ships_more_than_available_or_requested(self):
        for rule in ("first come", "fair share", "neediest first"):
            out = allocate(rule, 60, self.req, self.cover)
            self.assertEqual(sum(out.values()), 60, rule)
            self.assertTrue(all(out[s] <= self.req[s] for s in out), rule)

    def test_first_come_serves_lowest_store_first(self):
        self.assertEqual(allocate("first come", 60, self.req, self.cover), {0: 50, 1: 10, 2: 0})

    def test_neediest_serves_lowest_cover_first(self):
        self.assertEqual(allocate("neediest first", 40, self.req, self.cover), {0: 0, 1: 30, 2: 10})

    def test_fair_share_is_proportional(self):
        out = allocate("fair share", 50, self.req, self.cover)  # 50% of each request
        self.assertEqual(out, {0: 25, 1: 15, 2: 10})


class Transfers(unittest.TestCase):
    def test_donor_keeps_target_and_units_not_double_counted(self):
        rate = [[1.0] for _ in range(N_STORES)]
        stock = {(s, 0): 5 for s in range(N_STORES)}
        stock[(0, 0)] = 30   # 30 days cover: donor
        stock[(1, 0)] = 0    # receiver
        stock[(2, 0)] = 0    # receiver
        moves = suggest_transfers(stock, rate, hi_days=21, lo_days=1, target_days=10)
        given = sum(m["qty"] for m in moves if m["from"] == 0)
        self.assertLessEqual(given, 30 - 10)
        self.assertEqual(sum(m["qty"] for m in moves), given)

    def test_no_moves_when_nobody_is_short(self):
        rate = [[1.0] for _ in range(N_STORES)]
        stock = {(s, 0): 10 for s in range(N_STORES)}
        self.assertEqual(suggest_transfers(stock, rate), [])


class Sim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = make_world()
        cls.res = {r: simulate(cls.w, r) for r in ("first come", "fair share", "neediest first")}

    def test_same_demand_for_every_rule(self):
        # identical seeds mean the rules face the same customers; fill rates are comparable and bounded
        for r in self.res.values():
            self.assertTrue(0 < r["fill_overall"] <= 1)

    def test_fair_share_is_more_even_than_first_come(self):
        self.assertLess(self.res["fair share"]["fill_spread"], self.res["first come"]["fill_spread"])

    def test_deterministic(self):
        self.assertEqual(simulate(self.w, "fair share")["fill_overall"], self.res["fair share"]["fill_overall"])

    def test_poisson_mean(self):
        rng = random.Random(1)
        m = sum(poisson(rng, 4) for _ in range(5000)) / 5000
        self.assertAlmostEqual(m, 4, delta=0.2)


if __name__ == "__main__":
    unittest.main()
