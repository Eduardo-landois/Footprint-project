from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import Challenge


# Show every challenge (not just the ones you joined)
@login_required
def challenge_list(request):
    challenges = Challenge.objects.all()

    return render(request, 'challenges/challenge_list.html', {'challenges': challenges})


# Show one challenge and who joined it
@login_required
def challenge_detail(request, challenge_id):
    challenge = get_object_or_404(Challenge, id=challenge_id)
    members = challenge.members.all().order_by('username')

    return render(request, 'challenges/challenge_detail.html', {
        'challenge': challenge,
        'members': members,
    })
