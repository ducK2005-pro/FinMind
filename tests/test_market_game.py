"""Trading behavior, information causality and closed-market invariants."""
import unittest
from models.market import Settings, StockMarket, random_group_counts

class TradingGameTests(unittest.TestCase):
    def model(self, enabled=True, seed=42):
        return StockMarket(Settings(count=40, sessions=20, seed=seed, herd=.8,
            news=.1, group_counts=random_group_counts(40, seed), game_enabled=enabled))

    def test_opponents_affect_subjective_best_response(self):
        agent = next(iter(self.model().agents))
        agent.style, agent.signal, agent.threshold = 'Strategic', 0, .05
        agent.social_trust, agent.risk, agent.spread = 1, 0, .001
        self.assertEqual(agent.best_response(1)[0], 1)
        self.assertEqual(agent.best_response(-1)[0], -1)
        self.assertEqual(agent.best_response(0)[0], 0)

    def test_unaffordable_actions_are_excluded(self):
        agent = next(iter(self.model().agents))
        agent.cash = agent.shares = 0
        self.assertEqual(agent.best_response(1)[0], 0)
        self.assertEqual(agent.best_response(-1)[0], 0)

    def test_beliefs_do_not_see_same_session_opponents(self):
        model = self.model()
        model.step()
        beliefs = [a.crowd_belief for a in model.agents]
        for agent in model.agents:
            agent.intention = 1
        model.strategic_decisions()
        self.assertEqual(beliefs, [a.crowd_belief for a in model.agents])
        self.assertTrue(all(a.unique_id not in a.peers for a in model.agents))
        self.assertEqual(model.game_rounds, 1)

    def test_settlement_uses_model_quote_and_conserves_assets(self):
        model = self.model()
        agents = list(model.agents)
        for agent in agents: agent.intention = 0
        buyer, seller = agents[:2]
        buyer.intention, seller.intention = 1, -1
        model.price = 103
        cash, shares = sum(a.cash for a in agents), sum(a.shares for a in agents)
        model.settle_orders()
        self.assertEqual(len(model.trades), 1)
        self.assertEqual(model.trades[0]['price'], 103)
        self.assertAlmostEqual(sum(a.cash for a in agents), cash)
        self.assertEqual(sum(a.shares for a in agents), shares)

    def test_one_sided_orders_do_not_create_trades(self):
        model = self.model()
        agents = list(model.agents)
        before = [(a.cash, a.shares) for a in agents]
        for agent in agents: agent.intention = 1
        model.price = 105
        model.settle_orders()
        self.assertFalse(model.trades)
        self.assertEqual(model.price, 105)
        self.assertEqual(before, [(a.cash, a.shares) for a in agents])

    def test_price_matches_report_formula(self):
        model=self.model()
        model.run()
        for row in model.history[1:]:
            expected=max(-.08,min(.08,row['demand_component']+row['news_component']+row['price_noise']))
            self.assertAlmostEqual(row['price'],row['opening_price']*(1+expected),places=4)
            self.assertAlmostEqual(row['demand_component'],.038*row['imbalance'],places=6)
            self.assertLessEqual(abs(row['return_pct']),8)

    def test_initial_endowment_and_limits_match_report(self):
        model=self.model()
        self.assertTrue(all(a.cash==10000 and a.shares==100 for a in model.agents))
        with self.assertRaises(ValueError): Settings(count=201).validate()
        with self.assertRaises(ValueError): Settings(sessions=81).validate()

    def test_k_level_is_explicit_and_uses_only_past_snapshots(self):
        model=self.model()
        model.step()
        for a in model.agents:
            if a.style=='Strategic':
                self.assertIn(a.reasoning_level,(1,2,3))
                self.assertEqual(len(a.reasoning_path),3)
                forecast=.038*a.reasoning_path[a.reasoning_level-1]+.007*a.perceived_news
                self.assertAlmostEqual(a.forecast_return,max(-.08,min(.08,forecast)))
        for a in model.agents: a.intention=1
        model.prepare_reasoning_forecasts()
        first={key:list(value) for key,value in model.reasoning_forecasts.items()}
        for a in model.agents: a.intention=-1
        model.prepare_reasoning_forecasts()
        self.assertEqual(first,model.reasoning_forecasts)

    def test_game_comparison_preserves_external_news(self):
        enabled, disabled = self.model(), self.model(False)
        enabled.run()
        disabled.run()
        self.assertEqual([r['news'] for r in enabled.history], [r['news'] for r in disabled.history])
        self.assertEqual([r['fundamental_value'] for r in enabled.history],
                         [r['fundamental_value'] for r in disabled.history])
        self.assertNotEqual([r['price'] for r in enabled.history], [r['price'] for r in disabled.history])

    def test_closed_market_over_multiple_seeds(self):
        for seed in range(10):
            model = self.model(seed=seed)
            cash = sum(a.cash for a in model.agents)
            shares = sum(a.shares for a in model.agents)
            model.run()
            self.assertAlmostEqual(sum(a.cash for a in model.agents), cash, places=7)
            self.assertEqual(sum(a.shares for a in model.agents), shares)
            self.assertTrue(all(a.cash >= 0 and a.shares >= 0 for a in model.agents))
            for row in model.history:
                self.assertEqual(row['buy'] + row['sell'] + row['hold'], 40)
                self.assertEqual(row['unfilled_orders'], row['buy'] + row['sell'] - 2*row['volume'])
                if row['volume']:
                    self.assertAlmostEqual(row['price'], sum(t['price'] for t in row['trades'])/row['volume'], places=4)
                for trade in row['trades']:
                    self.assertAlmostEqual(trade['price'], row['price'],places=4)
                    self.assertNotEqual(trade['buyer'], trade['seller'])

    def test_inactive_investors_do_not_place_orders(self):
        model = self.model()
        model.run()
        self.assertTrue(any(not a.active for a in model.agents))
        self.assertTrue(all(a.intention == 0 and a.limit_price is None for a in model.agents if not a.active))
        self.assertGreater(len({a.learning_rate for a in model.agents}), 1)

if __name__ == '__main__':
    unittest.main()
