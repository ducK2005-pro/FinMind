"""Mesa 3.x multi-agent model; dữ liệu hoàn toàn giả lập, không phải dự báo đầu tư."""
import math
import random
from copy import copy
from dataclasses import dataclass

try:
    import mesa
except ImportError:
    mesa = None

TYPES = ('FOMO', 'Panic', 'Fundamental', 'Contrarian', 'Strategic')
ACTION_LABELS = {1: 'BUY', -1: 'SELL', 0: 'HOLD'}
MODEL_VERSION = 'finmind-mesa-v7-report'
DEMAND_IMPACT = .038
NEWS_IMPACT = .007
PRICE_NOISE_STD = .0045
RETURN_LIMIT = .08
BASE_AGENT = mesa.Agent if mesa is not None else object
BASE_MODEL = mesa.Model if mesa is not None else object


def random_group_counts(count, seed, fomo_share=None):
    """Draw a uniform random composition and round to exactly count investors."""
    rng = random.Random(f'composition:{seed}')
    weights = [rng.expovariate(1) for _ in TYPES]
    fixed_fomo = 0
    if fomo_share is not None:
        if not 0 <= fomo_share <= 1:
            raise ValueError('fomo_share: 0–1')
        fixed_fomo = round(count * fomo_share)
        weights = weights[1:]
    total_weight = sum(weights)
    quotas = [(count - fixed_fomo) * weight / total_weight for weight in weights]
    counts = [math.floor(quota) for quota in quotas]
    remainder = count - fixed_fomo - sum(counts)
    priority = sorted(range(len(counts)), key=lambda i: quotas[i] - counts[i], reverse=True)
    for i in priority[:remainder]:
        counts[i] += 1
    if fomo_share is not None:
        counts.insert(0, fixed_fomo)
    return tuple(counts)


@dataclass(frozen=True)
class Settings:
    count: int = 200
    sessions: int = 80
    seed: int = 42
    fomo_share: float = .25
    herd: float = .65
    news: float = .30
    initial_price: float = 100.0
    group_counts: tuple[int, ...] | None = None
    game_enabled: bool = True

    def validate(self):
        if not 20 <= self.count <= 200: raise ValueError('count: 20–200')
        if not 5 <= self.sessions <= 80: raise ValueError('sessions: 5–80')
        if not 0 <= self.fomo_share <= 1: raise ValueError('fomo_share: 0–1')
        if not 0 <= self.herd <= 2: raise ValueError('herd: 0–2')
        if not -1 <= self.news <= 1: raise ValueError('news: -1–1')
        if self.initial_price <= 0: raise ValueError('initial_price > 0')
        if self.group_counts is not None:
            if (len(self.group_counts) != len(TYPES)
                    or any(type(value) is not int or value < 0 for value in self.group_counts)
                    or sum(self.group_counts) != self.count):
                raise ValueError('group_counts: cần 5 số nguyên không âm có tổng bằng count')


class Investor(BASE_AGENT):
    def __init__(self, model, style, propensity, risk, valuation):
        super().__init__(model)
        self.style = style
        self.propensity = propensity
        self.risk = risk
        self.valuation = valuation
        self.cash = 10000.0
        self.shares = 100
        self.action = 'HOLD'
        self.intention = 0
        self.signal = 0.0
        self.threshold = 0.0
        self.behavioral_intention = 0
        self.expected_crowd = 0.0
        self.utilities = {}
        profile = random.Random(f'profile:{model.settings.seed}:{self.unique_id}')
        self.attention = profile.uniform(.35, .90)
        self.learning_rate = profile.uniform(.10, .40)
        self.social_trust = profile.uniform(.15, .75)
        self.information_delay = profile.randrange(3)
        self.observation_noise = profile.uniform(.08, .28)
        self.spread = profile.uniform(.001, .004)
        self.target_weight = profile.uniform(.15, .45)
        self.valuation_ratio = valuation / model.settings.initial_price
        self.perceived_news = 0.0
        self.crowd_belief = 0.0
        self.active = False
        self.limit_price = None  # Compatibility: this model does not use limit orders.
        self.filled = False
        self.fill_price = None
        self.expected_return = 0.0
        self.peers = ()
        self.reasoning_level = random.Random(f'k-level:{model.settings.seed}:{self.unique_id}').randint(1, 3)
        self.reasoning_path = []
        self.forecast_return = 0.0

    def decide(self):
        m = self.model
        rng = random.Random(f'observation:{m.settings.seed}:{m.round}:{self.unique_id}')
        observation = m.information_history[max(0, len(m.information_history) - 1 - self.information_delay)]
        momentum = max(-1, min(1, observation['return_pct'] / 100 * 22))
        self.perceived_news += self.learning_rate * (
            observation['news'] + rng.gauss(0, self.observation_noise) - self.perceived_news)
        peer_actions = [m.previous_actions[peer] for peer in self.peers]
        peer_pressure = sum(peer_actions) / len(peer_actions) if peer_actions else 0.0
        observed_crowd = .5 * observation['imbalance'] + .5 * peer_pressure
        self.crowd_belief += self.learning_rate * (observed_crowd - self.crowd_belief)
        self.expected_crowd = self.crowd_belief
        self.valuation += self.learning_rate * .15 * (
            observation['fundamental_value'] * self.valuation_ratio - self.valuation)
        mispricing = max(-1, min(1, (self.valuation - m.price) / m.price * 5))
        event = self.perceived_news
        if self.style == 'FOMO':
            signal = 1.1 * momentum * m.settings.herd + .6 * event + .20 * (self.propensity - .5)
        elif self.style == 'Panic':
            signal = 1.3 * momentum * m.settings.herd + .5 * event - .3 * self.risk * max(0, -momentum)
        elif self.style == 'Fundamental':
            signal = 1.45 * mispricing + .3 * event
        elif self.style == 'Contrarian':
            signal = -1.35 * momentum + .25 * mispricing
        else:
            # Level k reacts to a forecast of neighbors reasoning at k-1.
            # Forecasts use frozen last-session states, never actual future orders.
            self.reasoning_path = m.reasoning_forecasts[self.unique_id]
            depth = self.reasoning_level - 1 if m.settings.game_enabled else 0
            anticipated_demand = self.reasoning_path[depth]
            self.forecast_return = max(-RETURN_LIMIT, min(RETURN_LIMIT,
                DEMAND_IMPACT * anticipated_demand + NEWS_IMPACT * event))
            signal = .7 * (self.forecast_return / DEMAND_IMPACT) + .7 * mispricing
        signal += rng.gauss(0, .16)
        threshold = .16 + .15 * self.risk
        self.signal, self.threshold = signal, threshold
        self.intention = 1 if signal > threshold else -1 if signal < -threshold else 0
        self.behavioral_intention = self.intention
        self.active = rng.random() < self.attention
        if not self.active:
            self.intention = 0
        self.filled, self.fill_price, self.limit_price = False, None, None
        self.action = ACTION_LABELS[self.intention]

    def action_utilities(self, crowd):
        """Subjective one-step utility, normalized by one share's opening price.

        Opponents' anticipated net demand affects expected returns. Beliefs use
        lagged public/neighbor information only. Penalties are subjective;
        fees are not deducted from cash. No same-session perfect foresight.
        """
        alignment = {'FOMO': 1.2, 'Panic': 1.0, 'Fundamental': 0.0,
                     'Contrarian': -1.0, 'Strategic': .25}[self.style]
        social = self.model.settings.herd / (1 + self.model.settings.herd)
        expected_return = .018 * self.signal + .008 * self.social_trust * social * crowd
        weight = self.shares * self.model.price / max(1e-12, self.cash + self.shares * self.model.price)
        inventory = .012 * self.risk * (self.target_weight - weight)
        penalty = .012 * self.threshold + self.spread * .25
        self.expected_return = expected_return + inventory
        return {
            action: action * self.expected_return - penalty * abs(action)
            + .002 * social * self.social_trust * alignment * action * crowd
            for action in (0, 1, -1)
            if (action != 1 or self.cash >= self.model.price * 1.08)
            and (action != -1 or self.shares > 0)
        }

    def best_response(self, crowd):
        utilities = self.action_utilities(crowd)
        # HOLD wins exact ties; stable ordering makes seed replay deterministic.
        return max(utilities, key=utilities.get), utilities

class StockMarket(BASE_MODEL):
    def __init__(self, settings: Settings):
        if mesa is None:
            raise ImportError('Chưa cài Mesa. Chạy: python3 -m pip install -r requirements.txt')
        settings.validate()
        super().__init__(seed=settings.seed)
        self.settings = settings
        self.rng = random.Random(settings.seed)
        self.price = settings.initial_price
        self.last_return = 0.0
        self.current_news = 0.0
        self.round = 0
        self.history = []
        self.agent_rows = []
        self.previous_imbalance = 0.0
        self.game_rounds = 0
        self.game_gap = 0.0
        self.game_changed = 0
        self.decision_samples = []
        self.opening_price = self.price
        self.fundamental_value = self.price
        self.information_history = [{'news': 0.0, 'return_pct': 0.0, 'imbalance': 0.0,
                                     'fundamental_value': self.price}]
        self.trades = []
        self.price_noise = 0.0
        self.demand_component = self.news_component = 0.0
        styles = []
        if settings.group_counts is not None:
            for style, count in zip(TYPES, settings.group_counts):
                styles.extend([style] * count)
            random.Random(f'assignments:{settings.seed}').shuffle(styles)
        for i in range(settings.count):
            if settings.group_counts is None:
                style = ('FOMO' if i < round(settings.count * settings.fomo_share)
                         else self.rng.choice(TYPES[1:]))
            else:
                style = styles[i]
            Investor(self, style, self.rng.random(), self.rng.random(),
                     settings.initial_price * self.rng.uniform(.78, 1.24))
        investors = list(self.agents)
        ids = [a.unique_id for a in investors]
        for a in investors:
            neighbors = [identifier for identifier in ids if identifier != a.unique_id]
            rng = random.Random(f'network:{settings.seed}:{a.unique_id}')
            a.peers = tuple(rng.sample(neighbors, min(8, len(neighbors))))
        self.previous_actions = {identifier: 0 for identifier in ids}
        self.belief_snapshots = {a.unique_id: copy(a) for a in investors}
        self.reasoning_forecasts = {identifier: [0.0]*3 for identifier in ids}
        self._record(0, 0, settings.count, 0)

    def _record(self, buy, sell, hold, imbalance):
        self.history.append({'session': self.round, 'price': round(self.price, 5),
                             'return_pct': round(self.last_return * 100, 4),
                             'buy': buy, 'sell': sell, 'hold': hold,
                             'imbalance': round(imbalance, 5),
                             'news': round(self.current_news, 4),
                             'price_noise': self.price_noise,
                             'demand_component': self.demand_component,
                             'news_component': self.news_component,
                             'opening_price': self.opening_price,
                             'fundamental_value': self.fundamental_value,
                             'volume': len(self.trades),
                             'unfilled_orders': buy + sell - 2 * len(self.trades),
                             'active_agents': sum(a.active for a in self.agents),
                             'trades': self.trades,
                             'game_rounds': self.game_rounds,
                             'game_gap': self.game_gap,
                             'game_changed': self.game_changed,
                             'decision_samples': self.decision_samples})

    def strategic_decisions(self):
        """One bounded response per active investor using their own lagged belief.

        No common same-session iteration: agents cannot observe others' future
        choices. Inactive investors retain their portfolios, not stale orders.
        """
        self.game_rounds = int(self.settings.game_enabled)
        self.game_gap = 0.0
        self.game_changed = 0
        self.decision_samples = []
        sampled = {kind: 0 for kind in TYPES}
        for a in self.agents:
            best, a.utilities = a.best_response(a.crowd_belief)
            if not a.active:
                a.intention = 0
            elif self.settings.game_enabled:
                a.intention = best
            elif a.intention not in a.utilities:
                a.intention = 0
            a.action = ACTION_LABELS[a.intention]
            gap = max(a.utilities.values()) - a.utilities[a.intention]
            if a.active:
                self.game_gap = max(self.game_gap, gap)
                self.game_changed += a.intention != a.behavioral_intention
            if sampled[a.style] < 2:
                sampled[a.style] += 1
                self.decision_samples.append({
                    'id': a.unique_id, 'type': a.style, 'signal': a.signal,
                    'active': a.active, 'perceived_news': a.perceived_news,
                    'information_delay': a.information_delay,
                    'social_trust': a.social_trust,
                    'expected_crowd': a.expected_crowd,
                    'behavioral_action': ACTION_LABELS[a.behavioral_intention],
                    'utility_buy': a.utilities.get(1), 'utility_hold': a.utilities[0],
                    'utility_sell': a.utilities.get(-1), 'action': a.action,
                    'best_response_gap': gap,
                    'reasoning_level': a.reasoning_level if a.style == 'Strategic' else None,
                    'reasoning_path': a.reasoning_path if a.style == 'Strategic' else [],
                    'forecast_return_pct': a.forecast_return*100 if a.style == 'Strategic' else None,
                })

    def prepare_reasoning_forecasts(self):
        """Bounded network level-k extension, not the 2/3 number-game formula.

        Level zero is last observed actions. Each higher hypothetical level
        predicts best responses of the reference group using frozen past
        signals/portfolios. k=1/2/3 uses depth=0/1/2 respectively. All snapshots
        are read-only copies. This explicit modeling assumption is documented.
        """
        actions = dict(self.previous_actions)
        self.reasoning_forecasts = {a.unique_id: [] for a in self.agents}
        for depth in range(3):
            beliefs = {}
            for a in self.agents:
                beliefs[a.unique_id] = sum(actions[peer] for peer in a.peers)/len(a.peers) if a.peers else 0.0
                self.reasoning_forecasts[a.unique_id].append(beliefs[a.unique_id])
            if depth < 2:
                actions = {identifier: copy(snapshot).best_response(beliefs[identifier])[0]
                           for identifier, snapshot in self.belief_snapshots.items()}

    def settle_orders(self):
        """Pair valid orders at the aggregate model quote, one share per fill.

        The quote is set separately by imbalance/news/noise. No limit book or
        outside counterparty. Unmatched demand may move the model quote but
        cannot create an executed trade, money, or shares.
        """
        self.trades = []
        buyers = [a for a in self.agents if a.intention == 1 and a.cash >= self.price]
        sellers = [a for a in self.agents if a.intention == -1 and a.shares > 0]
        priority = random.Random(f'matching:{self.settings.seed}:{self.round}')
        priority.shuffle(buyers)
        priority.shuffle(sellers)
        for buyer, seller in zip(buyers, sellers):
            price = self.price
            buyer.cash -= price
            seller.cash += price
            buyer.shares += 1
            seller.shares -= 1
            for a in (buyer, seller):
                a.filled, a.fill_price = True, price
            self.trades.append({'buyer': buyer.unique_id, 'seller': seller.unique_id,
                                'price': price})
        agents_by_id = {a.unique_id: a for a in self.agents}
        for sample in self.decision_samples:
            agent = agents_by_id[sample['id']]
            sample.update(filled=agent.filled, fill_price=agent.fill_price)

    def step(self):
        self.round += 1
        environment = random.Random(f'environment:{self.settings.seed}:{self.round}')
        self.current_news = max(-1.5, min(1.5,
            .7 * self.current_news + .3 * self.settings.news + environment.gauss(0, .15)))
        self.fundamental_value *= 1 + .001 * self.current_news + environment.gauss(0, .001)
        # New information joins the feed now; agents use their own delay (0–2).
        feed = {'news': self.current_news, 'return_pct': self.last_return * 100,
                'imbalance': self.previous_imbalance, 'fundamental_value': self.fundamental_value}
        self.information_history.append(feed)
        self.prepare_reasoning_forecasts()
        self.agents.shuffle_do('decide')
        self.strategic_decisions()
        buy = sum(a.intention > 0 and a.cash >= self.price for a in self.agents)
        sell = sum(a.intention < 0 and a.shares > 0 for a in self.agents)
        hold = self.settings.count - buy - sell
        imbalance = (buy - sell) / self.settings.count
        self.opening_price = self.price
        self.price_noise = random.Random(f'price-noise:{self.settings.seed}:{self.round}').gauss(0, PRICE_NOISE_STD)
        self.demand_component = DEMAND_IMPACT * imbalance
        self.news_component = NEWS_IMPACT * self.current_news
        self.last_return = max(-RETURN_LIMIT, min(RETURN_LIMIT,
            self.demand_component + self.news_component + self.price_noise))
        self.price *= 1 + self.last_return
        self.settle_orders()
        self.previous_imbalance = imbalance
        self.previous_actions = {a.unique_id: a.intention for a in self.agents}
        self.belief_snapshots = {a.unique_id: copy(a) for a in self.agents}
        self._record(buy, sell, hold, imbalance)

    def run(self):
        for _ in range(self.settings.sessions):
            self.step()
        self.agent_rows = [{'id': a.unique_id, 'type': a.style,
                            'cash': round(a.cash, 2), 'shares': a.shares,
                            'equity': round(a.cash + a.shares * self.price, 2),
                            'last_action': a.action, 'filled': a.filled,
                            'fill_price': a.fill_price} for a in self.agents]
        return self.history


def metrics(rows):
    prices = [r['price'] for r in rows]
    peak = prices[0]
    max_dd = 0
    for price in prices:
        peak = max(peak, price)
        max_dd = min(max_dd, price / peak - 1)
    returns = [(prices[i] / prices[i-1] - 1) for i in range(1, len(prices))]
    mean_return = sum(returns) / len(returns) if returns else 0
    vol = (sum((r - mean_return)**2 for r in returns)/max(1, len(returns)-1))**.5 if returns else 0
    return {'end_price': prices[-1], 'total_return': (prices[-1]/prices[0]-1)*100,
            'max_drawdown': max_dd*100, 'daily_vol': vol*100}
