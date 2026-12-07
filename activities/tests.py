from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Run

User = get_user_model()

PASSWORD = 'RunFast2026!'


def make_run(user, title='Morning run', distance='3.10'):
    # A shortcut so each test doesn't repeat all the Run fields
    return Run.objects.create(user=user, title=title, date=date(2026, 12, 1),
                              distance=distance, hours=0, minutes=30, seconds=0)


def run_form(**changes):
    # The data a filled-in "Log a run" form sends. Tests change one field to test one rule.
    data = {
        'title': 'Morning run',
        'date': '2026-12-01',
        'distance': '3.10',
        'hours': '0',
        'minutes': '30',
        'seconds': '0',
        'notes': 'Felt good',
    }
    data.update(changes)
    return data


class RunListTests(TestCase):

    def setUp(self):
        self.maria = User.objects.create_user(username='maria', password=PASSWORD)
        self.carlos = User.objects.create_user(username='carlos', password=PASSWORD)

    def test_logged_out_is_sent_to_login(self):
        response = self.client.get(reverse('run_list'))
        self.assertRedirects(response, reverse('login') + '?next=' + reverse('run_list'))

    def test_shows_only_my_runs(self):
        make_run(self.maria, title='Maria run')
        make_run(self.carlos, title='Carlos run')
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.get(reverse('run_list'))

        self.assertContains(response, 'Maria run')
        self.assertNotContains(response, 'Carlos run')

    def test_empty_list_shows_message(self):
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.get(reverse('run_list'))

        self.assertContains(response, 'No runs yet.')


class AddRunTests(TestCase):

    def setUp(self):
        self.maria = User.objects.create_user(username='maria', password=PASSWORD)
        self.client.login(username='maria', password=PASSWORD)

    def test_form_loads(self):
        response = self.client.get(reverse('add_run'))
        self.assertEqual(response.status_code, 200)

    def test_valid_run_is_saved(self):
        response = self.client.post(reverse('add_run'), run_form())

        self.assertRedirects(response, reverse('run_list'))
        run = Run.objects.get()  # .get() with no filter: there must be exactly one run
        self.assertEqual(run.user, self.maria)  # saved for the logged-in user
        self.assertEqual(run.distance, Decimal('3.10'))
        self.assertEqual(run.minutes, 30)

    # The next tests send one bad field each. The run must not be saved,
    # and the form must show the matching error.

    def test_missing_date_is_rejected(self):
        response = self.client.post(reverse('add_run'), run_form(date=''))

        self.assertIn('Pick the date of your run.', response.context['errors'])
        self.assertEqual(Run.objects.count(), 0)

    def test_zero_distance_is_rejected(self):
        response = self.client.post(reverse('add_run'), run_form(distance='0'))

        self.assertIn('Distance must be more than 0 miles.', response.context['errors'])
        self.assertEqual(Run.objects.count(), 0)

    def test_distance_must_be_a_number(self):
        response = self.client.post(reverse('add_run'), run_form(distance='far'))

        self.assertIn('Enter the distance as a number, like 3.1.', response.context['errors'])
        self.assertEqual(Run.objects.count(), 0)

    def test_minutes_over_59_are_rejected(self):
        response = self.client.post(reverse('add_run'), run_form(minutes='75'))

        self.assertIn('Minutes and seconds must be 59 or less.', response.context['errors'])
        self.assertEqual(Run.objects.count(), 0)

    def test_zero_time_is_rejected(self):
        # Empty time boxes count as 0, and a run can't take 0 seconds
        response = self.client.post(reverse('add_run'), run_form(hours='', minutes='', seconds=''))

        self.assertIn('Enter how long your run took.', response.context['errors'])
        self.assertEqual(Run.objects.count(), 0)


class EditRunTests(TestCase):

    def setUp(self):
        self.maria = User.objects.create_user(username='maria', password=PASSWORD)
        self.carlos = User.objects.create_user(username='carlos', password=PASSWORD)
        self.run = make_run(self.maria)
        self.client.login(username='maria', password=PASSWORD)

    def test_form_is_filled_in(self):
        response = self.client.get(reverse('edit_run', args=[self.run.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['title'], 'Morning run')
        self.assertEqual(response.context['date'], '2026-12-01')

    def test_changes_are_saved(self):
        response = self.client.post(reverse('edit_run', args=[self.run.id]),
                                    run_form(title='Long run', distance='10.50', hours='1', minutes='45'))

        self.assertRedirects(response, reverse('run_list'))
        self.run.refresh_from_db()
        self.assertEqual(self.run.title, 'Long run')
        self.assertEqual(self.run.distance, Decimal('10.50'))
        self.assertEqual(self.run.hours, 1)

    def test_bad_changes_are_not_saved(self):
        self.client.post(reverse('edit_run', args=[self.run.id]), run_form(distance='0'))

        self.run.refresh_from_db()
        self.assertEqual(self.run.distance, Decimal('3.10'))  # unchanged

    def test_cannot_edit_someone_elses_run(self):
        carlos_run = make_run(self.carlos, title='Carlos run')

        response = self.client.post(reverse('edit_run', args=[carlos_run.id]), run_form(title='Hacked'))

        # 404 = not found: to Maria, Carlos's run doesn't exist
        self.assertEqual(response.status_code, 404)
        carlos_run.refresh_from_db()
        self.assertEqual(carlos_run.title, 'Carlos run')


class DeleteRunTests(TestCase):

    def setUp(self):
        self.maria = User.objects.create_user(username='maria', password=PASSWORD)
        self.carlos = User.objects.create_user(username='carlos', password=PASSWORD)
        self.run = make_run(self.maria)
        self.client.login(username='maria', password=PASSWORD)

    def test_get_only_asks_to_confirm(self):
        # Opening the page must not delete anything; only pressing the button (POST) does
        response = self.client.get(reverse('delete_run', args=[self.run.id]))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Run.objects.filter(id=self.run.id).exists())

    def test_post_deletes_the_run(self):
        response = self.client.post(reverse('delete_run', args=[self.run.id]))

        self.assertRedirects(response, reverse('run_list'))
        self.assertFalse(Run.objects.filter(id=self.run.id).exists())

    def test_cannot_delete_someone_elses_run(self):
        carlos_run = make_run(self.carlos)

        response = self.client.post(reverse('delete_run', args=[carlos_run.id]))

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Run.objects.filter(id=carlos_run.id).exists())

    def test_deleting_an_account_deletes_its_runs(self):
        # The Run model uses on_delete=CASCADE, so a user's runs go with them
        self.maria.delete()
        self.assertEqual(Run.objects.filter(user__username='maria').count(), 0)
