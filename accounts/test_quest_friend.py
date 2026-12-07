from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from activities.models import Run

User = get_user_model()

PASSWORD = 'RunFast2026!'


# Tests for picking who you race on the home page Quest Board.
# (Kept in their own file; Django runs every file whose name starts with "test".)
class QuestFriendTests(TestCase):

    def setUp(self):
        self.maria = User.objects.create_user(username='maria', password=PASSWORD)
        self.carlos = User.objects.create_user(username='carlos', password=PASSWORD)
        self.client.login(username='maria', password=PASSWORD)

    def test_no_friend_at_first(self):
        response = self.client.get(reverse('home'))

        self.assertIsNone(self.maria.quest_friend)
        self.assertContains(response, 'Pick a runner to race this week.')

    def test_picking_a_runner_saves_it(self):
        response = self.client.post(reverse('choose_quest_friend'), {'friend': self.carlos.id})

        self.assertRedirects(response, reverse('home'))
        self.maria.refresh_from_db()
        self.assertEqual(self.maria.quest_friend, self.carlos)

    def test_home_shows_the_picked_runner(self):
        # Carlos ran today, so his miles count for this week.
        # timezone.localdate() is "today" the same way the home view counts it.
        Run.objects.create(user=self.carlos, date=timezone.localdate(), distance='4.00', hours=0, minutes=40, seconds=0)
        self.maria.quest_friend = self.carlos
        self.maria.save()

        response = self.client.get(reverse('home'))

        self.assertEqual(response.context['other_user'], self.carlos)
        self.assertContains(response, '4.00')
        self.assertNotContains(response, 'Pick a runner to race this week.')

    def test_cannot_pick_yourself(self):
        self.client.post(reverse('choose_quest_friend'), {'friend': self.maria.id})

        self.maria.refresh_from_db()
        self.assertIsNone(self.maria.quest_friend)

    def test_no_one_clears_the_choice(self):
        self.maria.quest_friend = self.carlos
        self.maria.save()

        self.client.post(reverse('choose_quest_friend'), {'friend': ''})

        self.maria.refresh_from_db()
        self.assertIsNone(self.maria.quest_friend)

    def test_friend_deleting_account_clears_the_choice(self):
        # on_delete=SET_NULL: Maria's choice goes back to empty instead of breaking
        self.maria.quest_friend = self.carlos
        self.maria.save()

        self.carlos.delete()

        self.maria.refresh_from_db()
        self.assertIsNone(self.maria.quest_friend)

    def test_logged_out_is_sent_to_login(self):
        self.client.logout()

        response = self.client.post(reverse('choose_quest_friend'), {'friend': self.carlos.id})

        self.assertRedirects(response, reverse('login') + '?next=' + reverse('choose_quest_friend'),
                             fetch_redirect_response=False)
