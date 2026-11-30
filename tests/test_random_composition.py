"""Regression checks for random composition and reproducible paired scenarios."""
from collections import Counter
from dataclasses import asdict
import json
import unittest

from models.market import Settings, StockMarket, TYPES, random_group_counts


class RandomCompositionTests(unittest.TestCase):
    def test_counts_cover_population_and_seed_changes_composition(self):
        compositions = set()
        for seed in range(30):
            counts = random_group_counts(360, seed)
            self.assertEqual(sum(counts), 360)
            self.assertTrue(all(type(count) is int and count >= 0 for count in counts))
            self.assertEqual(counts, random_group_counts(360, seed))
            compositions.add(counts)
        self.assertGreater(len(compositions), 1)

    def test_fomo_endpoints_and_paired_allocation(self):
        for share in (0, .1, .7, 1):
            counts = random_group_counts(200, 42, share)
            self.assertEqual(counts[0], round(200 * share))
            self.assertEqual(sum(counts), 200)
        base = random_group_counts(200, 42, 0)
        paired = random_group_counts(200, 42, .7)
        for original, scaled in zip(base[1:], paired[1:]):
            self.assertLessEqual(abs(scaled - original * .3), 1)

    def test_json_config_replays_history_and_agents(self):
        counts = random_group_counts(40, 123)
        config = Settings(count=40, sessions=5, seed=123,
                          fomo_share=counts[0] / 40, group_counts=counts)
        first = StockMarket(config)
        first.run()
        replay = StockMarket(Settings(**json.loads(json.dumps(asdict(config)))))
        replay.run()
        self.assertEqual(first.history, replay.history)
        self.assertEqual(first.agent_rows, replay.agent_rows)
        actual = Counter(row['type'] for row in first.agent_rows)
        self.assertEqual(tuple(actual[kind] for kind in TYPES), counts)

    def test_paired_scenarios_keep_characteristics_and_news(self):
        markets = []
        for share in (.1, .7):
            model = StockMarket(Settings(
                count=40, sessions=5, seed=42, fomo_share=share,
                group_counts=random_group_counts(40, 42, share),
            ))
            markets.append(model)
        profiles = [[(a.propensity, a.risk, a.valuation) for a in m.agents] for m in markets]
        self.assertEqual(profiles[0], profiles[1])
        for model in markets:
            model.run()
        self.assertEqual([r['news'] for r in markets[0].history],
                         [r['news'] for r in markets[1].history])


if __name__ == '__main__':
    unittest.main()
