from django.conf import settings
from django.db import models


class FeedPreference(models.Model):
    # One row per user who has saved a feed privacy choice
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feed_preference',
    )
    # True means other people see "Someone" instead of this user's name
    hide_name = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.user} (hide name: {self.hide_name})'

