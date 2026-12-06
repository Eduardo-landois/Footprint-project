from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from activities.models import Run
from stats.calculations import format_pace, run_seconds

FEED_SIZE = 50  # how many recent runs to show


def build_item(run):
    # Wraps one run with the extra display values the template needs
    seconds = run_seconds(run)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return {
        'run': run,
        'duration': f'{hours}:{minutes:02d}:{secs:02d}',
        'pace': format_pace(seconds, run.distance),
    }


@login_required
def feed(request):
    # select_related('user') fetches each runner in the same query, so the page stays fast
    runs = Run.objects.select_related('user').order_by('-date', '-id')[:FEED_SIZE]
    return render(request, 'feed/feed.html', {
        'items': [build_item(run) for run in runs],
    })