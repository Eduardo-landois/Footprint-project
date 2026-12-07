from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

# Always get the user model this way, so it points at our custom accounts.User
User = get_user_model()

# One password for every test user. It passes Django's password rules.
PASSWORD = 'RunFast2026!'


# Each test runs on a fresh, empty test database, so tests never touch our real
# data and can't affect each other. self.client is a fake browser.


class UserModelTests(TestCase):

    def test_new_user_is_a_runner(self):
        user = User.objects.create_user(username='maria', password=PASSWORD)
        self.assertEqual(user.role, User.Role.RUNNER)


class HomePageTests(TestCase):

    def test_logged_out_sees_landing_page(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Leave your mark.')
        self.assertContains(response, reverse('signup'))  # the Sign up button

    def test_logged_in_sees_welcome_message(self):
        User.objects.create_user(username='maria', password=PASSWORD)
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Welcome back, maria!')
        self.assertNotContains(response, 'Leave your mark.')


class SignupTests(TestCase):

    def test_signup_page_loads(self):
        response = self.client.get(reverse('signup'))
        self.assertEqual(response.status_code, 200)

    def test_signup_creates_user_and_logs_them_in(self):
        response = self.client.post(reverse('signup'), {
            'username': 'maria',
            'email': 'maria@example.com',
            'password1': PASSWORD,
            'password2': PASSWORD,
        })

        # The new user goes to the home page...
        self.assertRedirects(response, reverse('home'))
        # ...the account exists and is a Runner...
        user = User.objects.get(username='maria')
        self.assertEqual(user.role, User.Role.RUNNER)
        # ...and they are logged in (Django keeps the logged-in user's id in the session)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.id)

    def test_mismatched_passwords_show_error(self):
        response = self.client.post(reverse('signup'), {
            'username': 'maria',
            'email': 'maria@example.com',
            'password1': PASSWORD,
            'password2': 'Different2026!',
        })

        # The form is shown again with an error, and no user is created
        self.assertEqual(response.status_code, 200)
        self.assertIn("The two passwords don't match.", response.context['errors'])
        self.assertFalse(User.objects.filter(username='maria').exists())

    def test_duplicate_username_shows_error(self):
        User.objects.create_user(username='maria', password=PASSWORD)

        response = self.client.post(reverse('signup'), {
            'username': 'maria',
            'email': 'other@example.com',
            'password1': PASSWORD,
            'password2': PASSWORD,
        })

        self.assertIn('That username is already taken.', response.context['errors'])
        self.assertEqual(User.objects.filter(username='maria').count(), 1)

    def test_weak_password_is_rejected(self):
        # "123" is too short, too common and all numbers
        self.client.post(reverse('signup'), {
            'username': 'maria',
            'email': 'maria@example.com',
            'password1': '123',
            'password2': '123',
        })

        self.assertFalse(User.objects.filter(username='maria').exists())


class LoginLogoutTests(TestCase):

    def setUp(self):
        # setUp runs before every test in this class
        User.objects.create_user(username='maria', password=PASSWORD)

    def test_login_with_correct_password(self):
        response = self.client.post(reverse('login'), {'username': 'maria', 'password': PASSWORD})

        self.assertRedirects(response, reverse('home'))
        self.assertIn('_auth_user_id', self.client.session)

    def test_login_with_wrong_password(self):
        response = self.client.post(reverse('login'), {'username': 'maria', 'password': 'wrong'})

        # The login page is shown again and nobody is logged in
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_is_a_post_and_redirects_home(self):
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_with_get_is_not_allowed(self):
        # Logging out changes something, so Django only allows it as a POST (405 = method not allowed)
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 405)


class ProfileTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='maria', email='maria@example.com', password=PASSWORD)

    def test_profile_redirects_to_login_when_logged_out(self):
        response = self.client.get(reverse('profile'))

        # @login_required sends them to the login page, remembering where they wanted to go
        self.assertRedirects(response, reverse('login') + '?next=' + reverse('profile'))

    def test_profile_shows_user_details(self):
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.get(reverse('profile'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'maria')
        self.assertContains(response, 'maria@example.com')
        self.assertContains(response, 'Runner')

    def test_edit_profile_saves_changes(self):
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.post(reverse('edit_profile'), {
            'first_name': 'Maria',
            'last_name': 'Lopez',
            'email': 'new@example.com',
        })

        self.assertRedirects(response, reverse('profile'))
        # refresh_from_db reloads the user, so we see what was saved
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Maria')
        self.assertEqual(self.user.last_name, 'Lopez')
        self.assertEqual(self.user.email, 'new@example.com')

    def test_edit_profile_rejects_bad_email(self):
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.post(reverse('edit_profile'), {
            'first_name': 'Maria',
            'last_name': 'Lopez',
            'email': 'not-an-email',
        })

        self.assertIn('Enter a valid email address.', response.context['errors'])
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'maria@example.com')  # unchanged

    def test_delete_account_removes_user(self):
        self.client.login(username='maria', password=PASSWORD)

        response = self.client.post(reverse('delete_account'))

        self.assertRedirects(response, reverse('home'))
        self.assertFalse(User.objects.filter(username='maria').exists())


class ManageUsersTests(TestCase):

    def setUp(self):
        self.runner = User.objects.create_user(username='runner', password=PASSWORD)
        self.admin = User.objects.create_user(username='admin', password=PASSWORD, role=User.Role.ADMIN)

    def test_logged_out_is_sent_to_login(self):
        response = self.client.get(reverse('user_list'))
        self.assertRedirects(response, reverse('login') + '?next=' + reverse('user_list'))

    def test_runner_is_blocked(self):
        self.client.login(username='runner', password=PASSWORD)

        response = self.client.get(reverse('user_list'))

        self.assertEqual(response.status_code, 403)  # 403 = forbidden

    def test_admin_can_see_user_list(self):
        self.client.login(username='admin', password=PASSWORD)

        response = self.client.get(reverse('user_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'runner')

    def test_superuser_can_see_user_list(self):
        # Superusers count as admins, even though their role is Runner
        User.objects.create_superuser(username='boss', email='boss@example.com', password=PASSWORD)
        self.client.login(username='boss', password=PASSWORD)

        response = self.client.get(reverse('user_list'))

        self.assertEqual(response.status_code, 200)

    def test_admin_can_change_a_role(self):
        self.client.login(username='admin', password=PASSWORD)

        response = self.client.post(reverse('change_role', args=[self.runner.id]), {'role': 'organizer'})

        self.assertRedirects(response, reverse('user_list'))
        self.runner.refresh_from_db()
        self.assertEqual(self.runner.role, User.Role.ORGANIZER)

    def test_runner_cannot_change_a_role(self):
        self.client.login(username='runner', password=PASSWORD)

        response = self.client.post(reverse('change_role', args=[self.admin.id]), {'role': 'runner'})

        self.assertEqual(response.status_code, 403)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.ADMIN)  # unchanged

    def test_admin_cannot_change_own_role(self):
        # Otherwise an admin could lock themselves out of this page
        self.client.login(username='admin', password=PASSWORD)

        self.client.post(reverse('change_role', args=[self.admin.id]), {'role': 'runner'})

        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, User.Role.ADMIN)

    def test_made_up_role_is_ignored(self):
        self.client.login(username='admin', password=PASSWORD)

        self.client.post(reverse('change_role', args=[self.runner.id]), {'role': 'king'})

        self.runner.refresh_from_db()
        self.assertEqual(self.runner.role, User.Role.RUNNER)
