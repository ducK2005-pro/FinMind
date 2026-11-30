"""Trò chơi 2/3: lựa chọn số nguyên 0–100."""
from statistics import mean


def score_game(guesses):
    if not guesses or any(type(x) is not int or not 0 <= x <= 100 for x in guesses):
        raise ValueError('Các lựa chọn phải là số nguyên trong [0, 100].')
    average = mean(guesses)
    target = (2 / 3) * average
    gaps = [abs(x - target) for x in guesses]
    best = min(gaps)
    return {'average': average, 'target': target,
            'winners': [i for i, g in enumerate(gaps) if abs(g-best) < 1e-10],
            'gaps': gaps}


def reasoning_levels(start=50, levels=8):
    return [round(start * (2/3)**k, 3) for k in range(levels+1)]
