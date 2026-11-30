"""Dependency-free tests for the classroom model and hash reproducibility."""
import unittest
from blockchain.audit import fingerprint
from models.beauty import score_game
from models.market import Settings, metrics


class LocalIntegrationTests(unittest.TestCase):
    def test_hash_ignores_dict_key_order(self):
        self.assertEqual(fingerprint({'a': 1, 'b': [2, 3]}),
                         fingerprint({'b': [2, 3], 'a': 1}))

    def test_hash_detects_change(self):
        self.assertNotEqual(fingerprint({'price': [100, 101]}),
                            fingerprint({'price': [100, 102]}))

    def test_beauty_target_and_winner(self):
        result = score_game([80, 60, 40, 30, 20])
        self.assertAlmostEqual(result['target'], 30.666666666)
        self.assertEqual(result['winners'], [3])

    def test_settings_and_metrics(self):
        Settings().validate()
        m = metrics([{'price': 100}, {'price': 110}, {'price': 90}])
        self.assertAlmostEqual(m['total_return'], -10)


if __name__ == '__main__':
    unittest.main()
