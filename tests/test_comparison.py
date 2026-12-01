"""Checks for the A/B comparison population."""
import unittest
from models.market import Settings, StockMarket
from models.comparison import comparison_group_counts

class ComparisonTests(unittest.TestCase):
    def test_comparison_group_counts_are_exact(self):
        self.assertEqual(comparison_group_counts(200,.1),(20,45,45,45,45))
        self.assertEqual(comparison_group_counts(200,.7),(140,15,15,15,15))
        for count in (20,40,200):
            for share in (0,.1,.7,1):
                counts=comparison_group_counts(count,share)
                self.assertEqual(sum(counts),count)
                self.assertLessEqual(max(counts[1:])-min(counts[1:]),1)

    def test_pair_changes_styles_but_not_initial_characteristics(self):
        models=[StockMarket(Settings(count=40,sessions=5,seed=1,fomo_share=share,
                                    group_counts=comparison_group_counts(40,share))) for share in (.1,.7)]
        profiles=[[(a.cash,a.shares,a.propensity,a.risk,a.valuation,a.peers,a.reasoning_level) for a in m.agents] for m in models]
        self.assertEqual(profiles[0],profiles[1])
        self.assertNotEqual([a.style for a in models[0].agents],[a.style for a in models[1].agents])

