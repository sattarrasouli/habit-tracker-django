from datetime import date, timedelta

from habits.streaks import Streaks, compute_streaks

TODAY = date(2026, 1, 14)  # a Wednesday


def ago(days: int, value: int = 1) -> tuple[date, int]:
    return TODAY - timedelta(days=days), value


def test_no_checkins():
    assert compute_streaks([], "daily", 1, TODAY) == Streaks(0, 0, 0)


def test_today_still_open_keeps_the_streak():
    assert compute_streaks([ago(1), ago(2)], "daily", 1, TODAY) == Streaks(2, 2, 0)


def test_a_missed_day_ends_it_but_the_longest_stays():
    assert compute_streaks([ago(0), ago(2), ago(3), ago(4)], "daily", 1, TODAY) == Streaks(1, 3, 1)


def test_a_day_counts_only_when_the_target_is_reached():
    assert compute_streaks([ago(0, 2), ago(1, 3), ago(2, 3)], "daily", 3, TODAY) == Streaks(2, 2, 2)


def test_weeks_run_from_monday_and_add_up():
    # Monday and Tuesday this week, Sunday and Monday last week, one day the week before.
    days = [ago(2), ago(1), ago(3), ago(9), ago(10)]
    assert compute_streaks(days, "weekly", 2, TODAY) == Streaks(2, 2, 2)


def test_weekly_streak_across_new_year():
    days = [(date(2025, 12, 22), 1), (date(2025, 12, 31), 1), (date(2026, 1, 5), 1)]
    assert compute_streaks(days, "weekly", 1, TODAY).current == 3
