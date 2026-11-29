from math import ceil, floor
from ..settings import SPEC


def evaluate(row, signals, y, limit, slack):
    a, b, c, d = signals
    if d > .74:
        # 双伤箱：压伤与高温脱水同时成立。先抢救压伤证据再限时水合，
        # 避免直接水合后压伤无法复验，也避免等待复验错过水合时限。
        if b > .72 and a > .6:
            return y + d + a * b, 2, SPEC['rescue_route'], None
        return y + d, 1, '机械伤复验', None
    if b > .72 and a > .6:
        return y + a * b, 2, '拆箱预冷并水合', None
    return y, int(y >= limit), '水合观察', None
