from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .calculations import summary


@login_required
def dashboard(request):
    # list() loads the runs once so we can loop over them several times
    runs = list(request.user.runs.all())

    return render(request, 'stats/dashboard.html', {
        'summary': summary(runs),
    })