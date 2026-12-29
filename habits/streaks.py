"""Streaks are counted in periods: days for daily habits, weeks from Monday for weekly ones."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta

from .models import Cadence


@dataclass(frozen=True)
class Streaks:
    current: int
    longest: int
    done_this_period: int


def period_start(day: date, cadence: str) -> date:
    return day - timedelta(days=day.weekday()) if cadence == Cadence.WEEKLY else day


def compute_streaks(checkins: Iterable[tuple[date, int]], cadence: str, target: int, today: date) -> Streaks:
    """`checkins` are pairs of day and value, in any order. A period counts once its values reach `target`."""
    step = timedelta(weeks=1) if cadence == Cadence.WEEKLY else timedelta(days=1)
    totals: dict[date, int] = defaultdict(int)
    for day, value in checkins:
        totals[period_start(day, cadence)] += value
    met = {start for start, total in totals.items() if total >= target}

    longest = run = 0
    previous = None
    for start in sorted(met):
        run = run + 1 if previous is not None and start - previous == step else 1
        longest = max(longest, run)
        previous = start

    this_period = period_start(today, cadence)
    # The present period is not over, so missing it so far does not end a streak.
    start = this_period if this_period in met else this_period - step
    current = 0
    while start in met:
        current += 1
        start -= step
    return Streaks(current=current, longest=longest, done_this_period=totals.get(this_period, 0))
