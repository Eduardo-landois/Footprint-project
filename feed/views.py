from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from activities.models import Run
from stats.calculations import format_pace, run_seconds

from .models import FeedPreference

FEED_SIZE = 50  # how many recent runs to show


def build_item(run, hidden_ids, viewer_id):
    # Wraps one run with the extra display values the template needs
    seconds = run_seconds(run)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return {
        'run': run,
        'duration': f'{hours}:{minutes:02d}:{secs:02d}',
        'pace': format_pace(seconds, run.distance),
        # Hide the name from everyone except the runner themselves
        'anonymous': run.user_id in hidden_ids and run.user_id != viewer_id,
    }


@login_required
def feed(request):
    # Ids of users who chose to hide their name
    hidden_ids = set(
        FeedPreference.objects.filter(hide_name=True).values_list('user_id', flat=True)
    )
    # select_related('user') fetches each runner in the same query, so the page stays fast
    runs = Run.objects.select_related('user').order_by('-date', '-id')[:FEED_SIZE]
    return render(request, 'feed/feed.html', {
        'items': [build_item(run, hidden_ids, request.user.id) for run in runs],
        'hide_name': request.user.id in hidden_ids,
    })


@login_required
def set_privacy(request):
    # Only a POST (the form) can change the setting
    if request.method == 'POST':
        preference, _ = FeedPreference.objects.get_or_create(user=request.user)
        # A checkbox is only sent by the browser when it is ticked
        preference.hide_name = 'hide_name' in request.POST
        preference.save()
    return redirect('feed')