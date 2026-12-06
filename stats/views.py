from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from .calculations import pace_trend, personal_records, summary, weekly_miles


@login_required
def dashboard(request):
    # list() loads the runs once so we can loop over them several times
    runs = list(request.user.runs.all())

    return render(request, 'stats/dashboard.html', {
        'summary': summary(runs),
        'weekly': weekly_miles(runs, timezone.localdate()),
        'pace': pace_trend(runs),
        'records': personal_records(runs),
    })