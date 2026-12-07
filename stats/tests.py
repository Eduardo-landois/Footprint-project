from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from activities.models import Run

from .calculations import (format_pace, pace_trend, personal_records, run_seconds,
                           summary, weekly_miles)

User = get_user_model()

# A fast password hasher keeps the tests quick. Only for tests, never put it in settings.py.
fast_passwords = override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])


def fake_run(run_date, miles, hours=0, minutes=0, seconds=0, run_id=1):
    # A stand-in for a Run, so the calculations can be tested without a database
    return SimpleNamespace(id=run_id, date=run_date, distance=Decimal(miles),
                           hours=hours, minutes=minutes, seconds=seconds)


class PaceTests(SimpleTestCase):
    def test_run_seconds(self):
        self.assertEqual(run_seconds(fake_run(date(2026, 12, 1), '3', 1, 2, 3)), 3723)

    def test_format_pace(self):
        self.assertEqual(format_pace(1800, Decimal('3')), '10:00')   # 30 min over 3 miles
        self.assertEqual(format_pace(1745, Decimal('3.1')), '9:23')  # 562.9 sec per mile
        self.assertEqual(format_pace(1805, Decimal('3')), '10:02')   # seconds are zero-padded

    def test_format_pace_with_nothing_to_divide(self):
        self.assertIsNone(format_pace(0, Decimal('3')))
        self.assertIsNone(format_pace(1800, Decimal('0')))


class SummaryTests(SimpleTestCase):
    def test_summary_with_no_runs(self):
        result = summary([])
        self.assertEqual(result['run_count'], 0)
        self.assertEqual(result['total_miles'], Decimal('0'))
        self.assertEqual(result['longest_run'], Decimal('0'))
        self.assertIsNone(result['average_pace'])

    def test_summary_numbers(self):
        runs = [fake_run(date(2026, 12, 1), '3', minutes=30), fake_run(date(2026, 12, 2), '5', minutes=50)]
        result = summary(runs)
        self.assertEqual(result['total_miles'], Decimal('8'))
        self.assertEqual(result['run_count'], 2)
        self.assertEqual(result['longest_run'], Decimal('5'))
        self.assertEqual(result['average_pace'], '10:00')  # 80 minutes over 8 miles


class WeeklyMilesTests(SimpleTestCase):
    # 2026-12-06 is a Sunday, so its week starts on Monday 2026-11-30
    TODAY = date(2026, 12, 6)

    def test_there_is_one_entry_per_week(self):
        result = weekly_miles([], self.TODAY)
        self.assertEqual(len(result), 8)
        self.assertEqual(result[0]['label'], 'Oct 12')
        self.assertEqual(result[-1]['label'], 'Nov 30')
        self.assertTrue(all(week['miles'] == 0 for week in result))

    def test_runs_land_in_the_right_week(self):
        runs = [
            fake_run(date(2026, 11, 30), '3'),  # Monday, this week
            fake_run(date(2026, 12, 6), '2'),   # Sunday, this week
            fake_run(date(2026, 11, 29), '4'),  # Sunday, last week
        ]
        result = weekly_miles(runs, self.TODAY)
        self.assertEqual(result[-1]['miles'], 5.0)
        self.assertEqual(result[-2]['miles'], 4.0)

    def test_runs_outside_the_window_are_ignored(self):
        runs = [fake_run(date(2026, 10, 11), '9'), fake_run(date(2026, 10, 12), '1')]
        result = weekly_miles(runs, self.TODAY)
        self.assertEqual(result[0]['miles'], 1.0)
        self.assertEqual(sum(week['miles'] for week in result), 1.0)


class PaceTrendTests(SimpleTestCase):
    def test_oldest_first_and_only_the_latest_runs(self):
        runs = [fake_run(date(2026, 12, day), '3', minutes=30, run_id=day) for day in range(1, 13)]
        result = pace_trend(runs, count=10)
        self.assertEqual(len(result), 10)
        self.assertEqual(result[0]['label'], 'Dec 03')
        self.assertEqual(result[-1]['label'], 'Dec 12')

    def test_pace_is_minutes_per_mile(self):
        result = pace_trend([fake_run(date(2026, 12, 1), '3', minutes=30)])
        self.assertEqual(result[0]['pace'], 10.0)

    def test_runs_without_a_time_are_skipped(self):
        runs = [fake_run(date(2026, 12, 1), '3'), fake_run(date(2026, 12, 2), '3', minutes=30, run_id=2)]
        self.assertEqual(len(pace_trend(runs)), 1)


class PersonalRecordTests(SimpleTestCase):
    def test_no_runs_means_no_records(self):
        self.assertIsNone(personal_records([]))

    def test_records(self):
        runs = [
            fake_run(date(2026, 11, 2), '10', minutes=100, run_id=1),   # longest, 10:00 pace
            fake_run(date(2026, 12, 1), '3', minutes=24, run_id=2),     # fastest, 8:00 pace
            fake_run(date(2026, 12, 3), '4', minutes=40, run_id=3),     # same week as the 3-miler
        ]
        records = personal_records(runs)
        self.assertEqual(records['longest_distance'], Decimal('10'))
        self.assertEqual(records['longest_date'], date(2026, 11, 2))
        self.assertEqual(records['fastest_pace'], '8:00')
        self.assertEqual(records['fastest_date'], date(2026, 12, 1))
        self.assertEqual(records['best_week_miles'], Decimal('10'))  # Dec 1 and Dec 3 add up to 7; Nov 2 week is 10
        self.assertEqual(records['best_week_start'], date(2026, 11, 2))

    def test_records_with_runs_that_have_no_time(self):
        records = personal_records([fake_run(date(2026, 12, 1), '3')])
        self.assertIsNone(records['fastest_pace'])
        self.assertEqual(records['longest_distance'], Decimal('3'))


@fast_passwords
class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('ryan', password='pw12345678')
        self.client.login(username='ryan', password='pw12345678')

    def test_dashboard_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('stats_dashboard')).status_code, 302)

    def test_empty_state(self):
        response = self.client.get(reverse('stats_dashboard'))
        self.assertContains(response, 'No runs yet')

    def test_dashboard_shows_my_numbers_only(self):
        other = User.objects.create_user('norb', password='pw12345678')
        today = timezone.localdate()
        Run.objects.create(user=self.user, date=today, distance='3.00', minutes=30)
        Run.objects.create(user=self.user, date=today, distance='5.00', minutes=50)
        Run.objects.create(user=other, date=today, distance='100.00', minutes=600)
        response = self.client.get(reverse('stats_dashboard'))
        self.assertContains(response, '8.00')            # my total miles
        self.assertContains(response, '10:00')           # my average pace
        self.assertContains(response, 'Personal records')
        self.assertNotContains(response, '108.00')       # norb's miles are not mixed in
