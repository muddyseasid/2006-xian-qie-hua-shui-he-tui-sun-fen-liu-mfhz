from math import ceil, floor
from ..settings import SPEC


def evaluate(row, signals, y, limit, slack):
    a, b, c, d = signals
    if d > .74:
        return y + d, 1, '机械伤复验', None
    if b > .72 and a > .6:
        return y + a * b, 2, '拆箱预冷并水合', None
    return y, int(y >= limit), '水合观察', None
