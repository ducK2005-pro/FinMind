"""Mesa 3.x multi-agent model; dữ liệu hoàn toàn giả lập, không phải dự báo đầu tư."""
import math
import random
from dataclasses import dataclass

try:
    import mesa
except ImportError:
    mesa = None

TYPES = ('FOMO', 'Panic', 'Fundamental', 'Contrarian', 'Strategic')
MODEL_VERSION = 'finmind-mesa-v4'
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

    def validate(self):
        if not 20 <= self.count <= 1500: raise ValueError('count: 20–1500')
        if not 5 <= self.sessions <= 365: raise ValueError('sessions: 5–365')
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
        self.shares = 30
        self.action = 'HOLD'
        self.intention = 0

    def decide(self):
        m = self.model
        momentum = max(-1, min(1, m.last_return * 22))
        mispricing = max(-1, min(1, (self.valuation - m.price) / m.price * 5))
        event = m.current_news
        if self.style == 'FOMO':
            signal = 1.75 * momentum * m.settings.herd + .6 * event + .20 * self.propensity
        elif self.style == 'Panic':
            signal = 1.9 * momentum * m.settings.herd + .5 * event - .16 * self.risk
        elif self.style == 'Fundamental':
            signal = 1.45 * mispricing + .3 * event
        elif self.style == 'Contrarian':
            signal = -1.35 * momentum + .25 * mispricing
        else:  # Strategic: ước lượng kỳ vọng số đông (không khẳng định trùng Beauty Contest)
            expected_crowd = .65 * momentum + .35 * event
            signal = .7 * expected_crowd + .7 * mispricing
        signal += m.rng.gauss(0, .16)
        threshold = .16 + .15 * self.risk
        self.intention = 1 if signal > threshold else -1 if signal < -threshold else 0
        self.action = ('BUY' if self.intention > 0 else 'SELL' if self.intention < 0 else 'HOLD')

    def execute(self, price):
        # Tồn kho và tiền mặt bị ràng buộc; 1 cổ phiếu/lệnh, không margin/short.
        if self.intention > 0 and self.cash >= price:
            self.cash -= price
            self.shares += 1
        elif self.intention < 0 and self.shares > 0:
            self.cash += price
            self.shares -= 1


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
        self._record(0, 0, settings.count, 0)

    def _record(self, buy, sell, hold, imbalance):
        self.history.append({'session': self.round, 'price': round(self.price, 5),
                             'return_pct': round(self.last_return * 100, 4),
                             'buy': buy, 'sell': sell, 'hold': hold,
                             'imbalance': round(imbalance, 5),
                             'news': round(self.current_news, 4)})

    def step(self):
        self.round += 1
        self.current_news = max(-1.5, min(1.5,
            self.settings.news + self.rng.gauss(0, .24)))
        # Quyết định đồng thời với cùng thông tin giá; tránh bất lợi thứ tự.
        self.agents.shuffle_do('decide')
        buyers = [a for a in self.agents if a.intention > 0 and a.cash >= self.price]
        sellers = [a for a in self.agents if a.intention < 0 and a.shares > 0]
        buy, sell = len(buyers), len(sellers)
        hold = self.settings.count - buy - sell
        imbalance = (buy - sell) / self.settings.count
        # Price impact là mô hình hóa rút gọn, KHÔNG phải sổ lệnh thực tế.
        self.last_return = max(-.08, min(.08,
            .038 * imbalance + .007 * self.current_news + self.rng.gauss(0, .0025)))
        self.price *= (1 + self.last_return)
        self.agents.shuffle_do('execute', self.price)
        self._record(buy, sell, hold, imbalance)

    def run(self):
        for _ in range(self.settings.sessions):
            self.step()
        self.agent_rows = [{'id': a.unique_id, 'type': a.style,
                            'cash': round(a.cash, 2), 'shares': a.shares,
                            'equity': round(a.cash + a.shares * self.price, 2),
                            'last_action': a.action} for a in self.agents]
        return self.history


def metrics(rows):
    prices = [r['price'] for r in rows]
    peak = prices[0]
    max_dd = 0
    for price in prices:
        peak = max(peak, price)
        max_dd = min(max_dd, price / peak - 1)
    returns = [(prices[i] / prices[i-1] - 1) for i in range(1, len(prices))]
    vol = (sum((r - sum(returns)/len(returns))**2 for r in returns)/max(1, len(returns)-1))**.5 if returns else 0
    return {'end_price': prices[-1], 'total_return': (prices[-1]/prices[0]-1)*100,
            'max_drawdown': max_dd*100, 'daily_vol': vol*100}
