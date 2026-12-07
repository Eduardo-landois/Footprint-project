from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from activities.models import Run

from .models import FeedPreference
from .views import FEED_SIZE

User = get_user_model()

PASSWORD = 'pw12345678'

# A fast password hasher keeps the tests quick. Only for tests, never put it in settings.py.
fast_passwords = override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])


@fast_passwords
class FeedTestCase(TestCase):
    def setUp(self):
        self.ryan = User.objects.create_user('ryan', password=PASSWORD)
        self.norb = User.objects.create_user('norb', password=PASSWORD)
        self.client.login(username='ryan', password=PASSWORD)

    def make_run(self, user, **overrides):
        data = {'user': user, 'date': date(2026, 12, 1), 'distance': '3.00', 'minutes': 30}
        data.update(overrides)
        return Run.objects.create(**data)


class FeedPageTests(FeedTestCase):
    def test_feed_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('feed')).status_code, 302)

    def test_empty_feed(self):
        self.assertContains(self.client.get(reverse('feed')), 'No runs yet')

    def test_feed_shows_everyones_runs(self):
        self.make_run(self.ryan, title='Ryan morning loop')
        self.make_run(self.norb, title='Norb evening jog')
        response = self.client.get(reverse('feed'))
        self.assertContains(response, 'Ryan morning loop')
        self.assertContains(response, 'Norb evening jog')

    def test_run_notes_are_never_shown(self):
        self.make_run(self.norb, notes='private note about my knee')
        self.assertNotContains(self.client.get(reverse('feed')), 'private note about my knee')

    def test_a_run_without_a_time_shows_na_for_pace(self):
        self.make_run(self.norb, minutes=0)
        self.assertContains(self.client.get(reverse('feed')), 'n/a')

    def test_only_the_latest_runs_are_shown(self):
        for number in range(FEED_SIZE + 5):
            self.make_run(self.norb, title=f'run number {number}')
        response = self.client.get(reverse('feed'))
        self.assertEqual(len(response.context['items']), FEED_SIZE)


class FeedPrivacyTests(FeedTestCase):
    def hide_norb(self):
        FeedPreference.objects.create(user=self.norb, hide_name=True)

    def test_a_hidden_runner_appears_as_someone(self):
        self.make_run(self.norb, title='Norb secret title', distance='5.00')
        self.hide_norb()
        response = self.client.get(reverse('feed'))
        self.assertContains(response, 'Someone ran 5.00 miles!')
        self.assertNotContains(response, 'norb')
        self.assertNotContains(response, 'Norb secret title')

    def test_the_distance_time_and_pace_still_show(self):
        self.make_run(self.norb, distance='5.00', minutes=50)
        self.hide_norb()
        response = self.client.get(reverse('feed'))
        self.assertContains(response, '5.00 mi')
        self.assertContains(response, '10:00')

    def test_runners_who_did_not_hide_are_still_named(self):
        self.make_run(self.norb)
        self.assertContains(self.client.get(reverse('feed')), 'norb')

    def test_you_still_see_your_own_name(self):
        self.make_run(self.ryan, title='My own title')
        FeedPreference.objects.create(user=self.ryan, hide_name=True)
        response = self.client.get(reverse('feed'))
        self.assertContains(response, 'My own title')
        self.assertNotContains(response, 'Someone ran')

    def test_the_switch_can_be_turned_on_and_off(self):
        self.client.post(reverse('feed_privacy'), {'hide_name': 'on'})
        self.assertTrue(FeedPreference.objects.get(user=self.ryan).hide_name)
        self.client.post(reverse('feed_privacy'), {})  # an unticked checkbox sends nothing
        self.assertFalse(FeedPreference.objects.get(user=self.ryan).hide_name)

    def test_the_switch_needs_a_post(self):
        self.client.get(reverse('feed_privacy'))
        self.assertFalse(FeedPreference.objects.filter(user=self.ryan).exists())

    def test_the_switch_requires_login(self):
        self.client.logout()
        response = self.client.post(reverse('feed_privacy'), {'hide_name': 'on'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(FeedPreference.objects.count(), 0)

    def test_the_setting_is_removed_with_the_account(self):
        self.hide_norb()
        self.norb.delete()
        self.assertEqual(FeedPreference.objects.count(), 0)
