from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Run

User = get_user_model()

PASSWORD = 'pw12345678'

# A fast password hasher keeps the tests quick. Only for tests, never put it in settings.py.
fast_passwords = override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])




@fast_passwords
class RunTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('ryan', password=PASSWORD)
        self.other = User.objects.create_user('norb', password=PASSWORD)
        self.client.login(username='ryan', password=PASSWORD)

    def post_run(self, **overrides):
        data = {'title': 'Loop', 'date': '2026-12-01', 'distance': '3.1',
                'hours': '0', 'minutes': '30', 'seconds': '0', 'notes': ''}
        data.update(overrides)
        return self.client.post(reverse('add_run'), data)

# Extra tests for the run form: bad input must show an error, never crash.
class RunFormValidationTests(RunTestCase):
    def test_a_valid_run_is_saved(self):
        response = self.post_run()
        self.assertRedirects(response, reverse('run_list'))
        run = Run.objects.get(user=self.user)
        self.assertEqual(str(run.distance), '3.10')
        self.assertEqual(run.minutes, 30)

    def test_empty_time_boxes_count_as_zero(self):
        self.post_run(hours='', minutes='25', seconds='')
        run = Run.objects.get(user=self.user)
        self.assertEqual((run.hours, run.minutes, run.seconds), (0, 25, 0))

    def test_bad_input_is_rejected_without_saving(self):
        bad_inputs = {
            'zero distance': {'distance': '0'},
            'negative distance': {'distance': '-2'},
            'text distance': {'distance': 'far'},
            'nan distance': {'distance': 'nan'},
            'infinite distance': {'distance': 'inf'},
            'distance too big for the database': {'distance': '1000'},
            'minutes over 59': {'minutes': '60'},
            'seconds over 59': {'seconds': '75'},
            'no time at all': {'hours': '0', 'minutes': '0', 'seconds': '0'},
            'text in a time box': {'minutes': 'abc'},
            'absurdly large hours': {'hours': '99999999999999999999'},
            'missing date': {'date': ''},
        }
        for name, overrides in bad_inputs.items():
            with self.subTest(name):
                response = self.post_run(**overrides)
                # 200 means the form was shown again with an error (a crash would be 500)
                self.assertEqual(response.status_code, 200)
        self.assertEqual(Run.objects.count(), 0)

    def test_the_largest_allowed_distance_works(self):
        response = self.post_run(distance='999.99')
        self.assertRedirects(response, reverse('run_list'))


