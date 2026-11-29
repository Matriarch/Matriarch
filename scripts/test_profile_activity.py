import unittest
from datetime import date

from profile_activity import calendar_counts, streaks


class ActivityTests(unittest.TestCase):
    def test_count_is_read_from_the_matching_tooltip(self):
        source = """
        <td id="day-b" class="ContributionCalendar-day" data-date="2026-02-02"></td>
        <tool-tip for="day-a">1,024 contributions on February 1st.</tool-tip>
        <td id="day-a" class="ContributionCalendar-day" data-date="2026-02-01"></td>
        <tool-tip for="day-b">No contributions on February 2nd.</tool-tip>
        """
        self.assertEqual(
            calendar_counts(source), {date(2026, 2, 1): 1024, date(2026, 2, 2): 0}
        )

    def test_missing_tooltip_is_an_error(self):
        with self.assertRaises(ValueError):
            calendar_counts('<td id="day-a" class="ContributionCalendar-day" data-date="2026-02-01">')

    def test_current_streak_spans_year_boundary_and_allows_today_to_be_empty(self):
        counts = {date(2025, 12, 30): 1, date(2025, 12, 31): 3, date(2026, 1, 1): 1}
        self.assertEqual(streaks(counts, date(2026, 1, 2)), (3, 3))
        self.assertEqual(streaks(counts, date(2026, 1, 3)), (0, 3))

    def test_longest_streak_does_not_join_separated_days(self):
        counts = {date(2026, 1, 1): 1, date(2026, 1, 3): 1}
        self.assertEqual(streaks(counts, date(2026, 1, 3)), (1, 1))
