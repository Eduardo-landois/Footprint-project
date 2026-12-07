from django.contrib.auth.models import AbstractUser # Django's built-in user (username, password, email, etc.)
from django.db import models


class User(AbstractUser):
    tokens = models.PositiveIntegerField(default=0)  # number of tokens the user has earned
    class Role(models.TextChoices):
        RUNNER = "runner", "Runner"     # Logs runs and joins challenges
        ORGANIZER = "organizer", "Challenge Organizer"      # Can also create and manage challenges
        ADMIN = "admin", "Admin"        # Can also moderate posts and remove suspicious runs


    # New column added on top of the built-in ones.
    # choices: only the three roles above are allowed (shows as a dropdown in admin).
    # default: new users are Runners unless changed.
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.RUNNER)
    

    # The runner this user races on the home page Quest Board. Optional.
    # 'self' means it points at another User.
    # SET_NULL: if that runner deletes their account, this just goes back to empty.
    # related_name='+': we never need "who picked me", so Django skips that reverse link.
    quest_friend = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='+')

    def __str__(self):
        # How a user appears as text (admin panel, dropdowns).
        # Without this, it would show "User object (1)".
        return self.username