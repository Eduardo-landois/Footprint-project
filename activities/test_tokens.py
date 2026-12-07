from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from challenges.models import Challenge, ChallengeMembership

User = get_user_model()

PASSWORD = 'pw12345678'

# A fast password hasher keeps the tests quick. Only for tests, never put it in settings.py.
fast_passwords = override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])


# Tests for the token reward you get when a logged run completes a challenge.
@fast_passwords
class TokenRewardTests(TestCase):
    def setUp(self):
        self.runner = User.objects.create_user('ryan', password=PASSWORD)
        self.organizer = User.objects.create_user('norb', password=PASSWORD, role='organizer')
        today = timezone.localdate()
        self.challenge = Challenge.objects.create(
            creator=self.organizer, title='5 mile week', description='',
            goal_miles=Decimal('5'), token_reward=50,
            start_date=today - timedelta(days=1), end_date=today + timedelta(days=5))
        self.client.login(username='ryan', password=PASSWORD)
        self.client.post(reverse('join_challenge', args=[self.challenge.id]))

    def log_run(self, distance):
        return self.client.post(reverse('add_run'), {
            'title': 'Run', 'date': timezone.localdate().isoformat(), 'distance': distance,
            'hours': '0', 'minutes': '30', 'seconds': '0', 'notes': ''})

    def membership(self):
        return ChallengeMembership.objects.get(user=self.runner, challenge=self.challenge)

    def test_no_tokens_before_the_goal_is_reached(self):
        self.log_run('2')
        self.runner.refresh_from_db()
        self.assertEqual(self.runner.tokens, 0)
        self.assertIsNone(self.membership().completed_at)

    def test_reaching_the_goal_pays_the_reward(self):
        self.log_run('2')
        self.log_run('3')
        self.runner.refresh_from_db()
        self.assertEqual(self.runner.tokens, 50)
        self.assertIsNotNone(self.membership().completed_at)

    def test_the_reward_is_only_paid_once(self):
        self.log_run('5')
        self.log_run('5')
        self.runner.refresh_from_db()
        self.assertEqual(self.runner.tokens, 50)

    def test_the_home_page_shows_the_earned_tokens(self):
        self.log_run('5')
        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['total_tokens'], 50)
