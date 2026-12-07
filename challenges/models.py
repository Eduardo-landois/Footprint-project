from django.conf import settings
from django.db import models


class Challenge(models.Model):
    # Who made it. If they delete their account, the challenge stays with no
    # creator (SET_NULL), so the runners who joined don't lose it.
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='created_challenges')
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    goal_miles = models.DecimalField(max_digits=6, decimal_places=2)  # total miles to run, e.g. 50.00
    start_date = models.DateField()
    end_date = models.DateField()
    token_reward = models.PositiveIntegerField(default=0)  # number of tokens to reward for completing the challenge
    # Who joined. One challenge has many users, and one user can join many challenges.
    # related_name='joined_challenges' lets us write user.joined_challenges.all()
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='joined_challenges')


    class Meta:
        ordering = ['-start_date']  # newest challenges first

    def __str__(self):
        return self.title

class ChallengeMembership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='memberships')
    accepted_at = models.DateTimeField(auto_now_add=True)
    reward_claimed = models.BooleanField(default=False) 
    completed_at = models.DateTimeField(null=True, blank=True)   

    class Meta:
        unique_together = ('user', 'challenge')  # Prevent duplicate memberships
