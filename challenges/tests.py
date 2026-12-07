from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from activities.models import Run

from .models import Challenge, ChallengeMembership
from .views import get_standings, has_ended

User = get_user_model()

PASSWORD = 'pw12345678'
DAY = timedelta(days=1)

# A fast password hasher keeps the tests quick. Only for tests, never put it in settings.py.
fast_passwords = override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])


def make_user(username, role=User.Role.RUNNER):
    return User.objects.create_user(username=username, password=PASSWORD, role=role)


def make_challenge(creator, **overrides):
    # By default: started 5 days ago, ends in 5 days, 10 mile goal
    today = timezone.localdate()
    data = {'creator': creator, 'title': 'Test Challenge', 'goal_miles': '10',
            'start_date': today - 5 * DAY, 'end_date': today + 5 * DAY, 'token_reward': 50}
    data.update(overrides)
    challenge = Challenge.objects.create(**data)
    challenge.refresh_from_db()  # turns text like '10' into a real number
    return challenge


@fast_passwords
class ChallengeTestCase(TestCase):
    def setUp(self):
        self.runner = make_user('runner1')
        self.organizer = make_user('organizer1', role=User.Role.ORGANIZER)
        self.other_organizer = make_user('organizer2', role=User.Role.ORGANIZER)
        self.admin = make_user('admin1', role=User.Role.ADMIN)

    def login(self, user):
        self.client.login(username=user.username, password=PASSWORD)


class CreateChallengeTests(ChallengeTestCase):
    def challenge_data(self, **overrides):
        today = timezone.localdate()
        data = {'title': 'New Challenge', 'description': 'Run far', 'goal_miles': '25',
                'token_reward': '100', 'start_date': str(today), 'end_date': str(today + 7 * DAY)}
        data.update(overrides)
        return data

    def test_challenge_pages_require_login(self):
        challenge = make_challenge(self.organizer)
        for url in [reverse('challenge_list'), reverse('challenge_detail', args=[challenge.id])]:
            with self.subTest(url):
                self.assertEqual(self.client.get(url).status_code, 302)

    def test_a_runner_cannot_create_a_challenge(self):
        self.login(self.runner)
        response = self.client.post(reverse('add_challenge'), self.challenge_data())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Challenge.objects.count(), 0)

    def test_organizers_and_admins_can_create_a_challenge(self):
        for user in (self.organizer, self.admin):
            with self.subTest(user.username):
                self.login(user)
                response = self.client.post(reverse('add_challenge'), self.challenge_data(title=user.username))
                challenge = Challenge.objects.get(title=user.username)
                self.assertRedirects(response, reverse('challenge_detail', args=[challenge.id]))
                self.assertEqual(challenge.creator, user)
                self.assertEqual(challenge.token_reward, 100)

    def test_a_blank_token_reward_means_zero(self):
        self.login(self.organizer)
        self.client.post(reverse('add_challenge'), self.challenge_data(token_reward=''))
        self.assertEqual(Challenge.objects.get().token_reward, 0)

    def test_bad_input_is_rejected_without_saving(self):
        self.login(self.organizer)
        bad_inputs = {
            'no title': {'title': ''},
            'goal too small': {'goal_miles': '0'},
            'goal too big': {'goal_miles': '10000'},
            'goal is text': {'goal_miles': 'lots'},
            'end before start': {'end_date': str(timezone.localdate() - 3 * DAY)},
            'no dates': {'start_date': '', 'end_date': ''},
            'text token reward': {'token_reward': 'abc'},
            'negative token reward': {'token_reward': '-5'},
            'decimal token reward': {'token_reward': '2.5'},
            'huge token reward': {'token_reward': '99999999999'},
        }
        for name, overrides in bad_inputs.items():
            with self.subTest(name):
                response = self.client.post(reverse('add_challenge'), self.challenge_data(**overrides))
                # 200 means the form was shown again with an error (a crash would be 500)
                self.assertEqual(response.status_code, 200)
        self.assertEqual(Challenge.objects.count(), 0)


class EditAndDeleteChallengeTests(ChallengeTestCase):
    def edit_data(self, **overrides):
        today = timezone.localdate()
        data = {'title': 'Edited', 'description': '', 'goal_miles': '20', 'token_reward': '5',
                'start_date': str(today), 'end_date': str(today + 3 * DAY)}
        data.update(overrides)
        return data

    def test_the_creator_can_edit_and_delete(self):
        challenge = make_challenge(self.organizer)
        self.login(self.organizer)
        self.client.post(reverse('edit_challenge', args=[challenge.id]), self.edit_data())
        challenge.refresh_from_db()
        self.assertEqual(challenge.title, 'Edited')
        self.client.post(reverse('delete_challenge', args=[challenge.id]))
        self.assertFalse(Challenge.objects.exists())

    def test_another_organizer_cannot_edit_or_delete(self):
        challenge = make_challenge(self.organizer)
        self.login(self.other_organizer)
        edit = self.client.post(reverse('edit_challenge', args=[challenge.id]), self.edit_data())
        delete = self.client.post(reverse('delete_challenge', args=[challenge.id]))
        self.assertEqual(edit.status_code, 403)
        self.assertEqual(delete.status_code, 403)
        challenge.refresh_from_db()
        self.assertEqual(challenge.title, 'Test Challenge')

    def test_a_runner_cannot_edit(self):
        challenge = make_challenge(self.organizer)
        self.login(self.runner)
        response = self.client.post(reverse('edit_challenge', args=[challenge.id]), self.edit_data())
        self.assertEqual(response.status_code, 403)

    def test_an_admin_can_edit_any_challenge(self):
        challenge = make_challenge(self.organizer)
        self.login(self.admin)
        self.client.post(reverse('edit_challenge', args=[challenge.id]), self.edit_data())
        challenge.refresh_from_db()
        self.assertEqual(challenge.title, 'Edited')

    def test_a_bad_token_reward_does_not_crash_edit(self):
        challenge = make_challenge(self.organizer)
        self.login(self.organizer)
        response = self.client.post(reverse('edit_challenge', args=[challenge.id]),
                                    self.edit_data(token_reward='abc'))
        self.assertEqual(response.status_code, 200)
        challenge.refresh_from_db()
        self.assertEqual(challenge.token_reward, 50)

    def test_deleting_the_creator_keeps_the_challenge(self):
        challenge = make_challenge(self.organizer)
        self.organizer.delete()
        challenge.refresh_from_db()
        self.assertIsNone(challenge.creator)


class JoinAndLeaveTests(ChallengeTestCase):
    def setUp(self):
        super().setUp()
        self.challenge = make_challenge(self.organizer)
        self.login(self.runner)

    def test_post_joins_the_challenge(self):
        response = self.client.post(reverse('join_challenge', args=[self.challenge.id]))
        self.assertRedirects(response, reverse('challenge_detail', args=[self.challenge.id]))
        self.assertIn(self.runner, self.challenge.members.all())

    def test_joining_twice_does_not_duplicate(self):
        for _ in range(2):
            self.client.post(reverse('join_challenge', args=[self.challenge.id]))
        self.assertEqual(self.challenge.members.count(), 1)
        self.assertEqual(ChallengeMembership.objects.filter(challenge=self.challenge).count(), 1)

    def test_opening_the_join_address_directly_does_not_join(self):
        # Joining changes the database, so only POST is allowed (405 = method not allowed)
        response = self.client.get(reverse('join_challenge', args=[self.challenge.id]))
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.challenge.members.count(), 0)

    def test_cannot_join_a_challenge_that_has_ended(self):
        today = timezone.localdate()
        ended = make_challenge(self.organizer, start_date=today - 20 * DAY, end_date=today - 10 * DAY)
        response = self.client.post(reverse('join_challenge', args=[ended.id]))
        self.assertRedirects(response, reverse('challenge_detail', args=[ended.id]))
        self.assertEqual(ended.members.count(), 0)

    def test_leave_removes_me(self):
        self.client.post(reverse('join_challenge', args=[self.challenge.id]))
        self.client.post(reverse('leave_challenge', args=[self.challenge.id]))
        self.assertEqual(self.challenge.members.count(), 0)

    def test_leave_needs_a_post(self):
        self.client.post(reverse('join_challenge', args=[self.challenge.id]))
        self.client.get(reverse('leave_challenge', args=[self.challenge.id]))
        self.assertEqual(self.challenge.members.count(), 1)

    def test_the_end_date_itself_is_still_open(self):
        today = timezone.localdate()
        self.assertFalse(has_ended(make_challenge(self.organizer, end_date=today)))
        self.assertTrue(has_ended(make_challenge(self.organizer, end_date=today - DAY)))

    def test_the_old_quest_board_page_is_gone(self):
        response = self.client.get('/challenges/challenges/')
        self.assertEqual(response.status_code, 404)


class LeaderboardTests(ChallengeTestCase):
    def setUp(self):
        super().setUp()
        self.today = timezone.localdate()
        self.challenge = make_challenge(self.organizer)

    def join(self, user):
        # Pretend the user joined two hours ago, so runs logged "now" come after joining
        self.challenge.members.add(user)
        ChallengeMembership.objects.update_or_create(user=user, challenge=self.challenge)
        ChallengeMembership.objects.filter(user=user, challenge=self.challenge).update(
            accepted_at=timezone.now() - timedelta(hours=2))

    def add_run(self, user, miles, run_date=None, logged_hours_ago=0):
        run = Run.objects.create(user=user, date=run_date or self.today, distance=miles, minutes=30)
        # created_at is set automatically, so move it to get a predictable "logged at" time
        Run.objects.filter(pk=run.pk).update(created_at=timezone.now() - timedelta(hours=logged_hours_ago))
        return run

    def standings(self):
        return {row['user'].username: row for row in get_standings(self.challenge)}

    def test_members_are_ranked_by_miles(self):
        for user, miles in ((self.runner, '3'), (self.organizer, '7'), (self.admin, '5')):
            self.join(user)
            self.add_run(user, miles)
        ranked = [row['user'].username for row in get_standings(self.challenge)]
        self.assertEqual(ranked, ['organizer1', 'admin1', 'runner1'])

    def test_miles_are_added_up(self):
        self.join(self.runner)
        self.add_run(self.runner, '3')
        self.add_run(self.runner, '2.5')
        self.assertEqual(self.standings()['runner1']['miles'], Decimal('5.5'))

    def test_runs_outside_the_challenge_dates_do_not_count(self):
        self.join(self.runner)
        self.add_run(self.runner, '3')
        self.add_run(self.runner, '5', run_date=self.today - 10 * DAY)
        self.add_run(self.runner, '4', run_date=self.today + 10 * DAY)
        self.assertEqual(self.standings()['runner1']['miles'], Decimal('3'))

    def test_runs_logged_before_joining_do_not_count(self):
        self.add_run(self.runner, '5', logged_hours_ago=5)  # logged 5 hours ago
        self.join(self.runner)                              # joined 2 hours ago
        self.add_run(self.runner, '2')                      # logged now
        self.assertEqual(self.standings()['runner1']['miles'], Decimal('2'))

    def test_other_peoples_runs_do_not_count(self):
        self.join(self.runner)
        self.add_run(self.organizer, '9')
        self.assertEqual(self.standings()['runner1']['miles'], Decimal('0'))

    def test_goal_reached_and_progress_percent(self):
        self.join(self.runner)
        self.join(self.organizer)
        self.add_run(self.runner, '4')
        self.add_run(self.organizer, '12')
        rows = self.standings()
        self.assertEqual(rows['runner1']['percent'], 40)
        self.assertFalse(rows['runner1']['reached_goal'])
        self.assertEqual(rows['organizer1']['percent'], 100)  # capped at 100
        self.assertTrue(rows['organizer1']['reached_goal'])

    def test_the_challenge_page_shows_the_leaderboard(self):
        self.join(self.runner)
        self.add_run(self.runner, '3')
        self.client.login(username='runner1', password=PASSWORD)
        response = self.client.get(reverse('challenge_detail', args=[self.challenge.id]))
        self.assertContains(response, 'Leaderboard')
        self.assertContains(response, '3.00 / 10.00')
