import math
from datetime import date as today_date
from django.utils import timezone
from django.db.models import Sum
from challenges.models import ChallengeMembership
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Run


def check_run(date, distance, hours, minutes, seconds):
    # Used by add_run and edit_run so the rules are only written once.
    # Returns a list of error messages (empty list = everything is fine).
    errors = []

    if not date:
        errors.append('Pick the date of your run.')

    try:
        miles = float(distance)
        if not math.isfinite(miles):
            # float() accepts words like "nan" and "inf", which are not real distances
            errors.append('Enter the distance as a number, like 3.1.')
        elif miles <= 0:
            errors.append('Distance must be more than 0 miles.')
        elif miles > 999.99:
            # The database column holds at most 999.99
            errors.append('Distance must be 999.99 miles or less.')
    except ValueError:
        errors.append('Enter the distance as a number, like 3.1.')

    # isascii() matters: isdigit() alone also accepts superscript digits
    if not all(part.isascii() and part.isdigit() for part in (hours, minutes, seconds)):
        errors.append('Hours, minutes and seconds must be whole numbers.')
    elif int(hours) > 99:
        errors.append('Hours must be 99 or less.')
    elif int(minutes) > 59 or int(seconds) > 59:
        errors.append('Minutes and seconds must be 59 or less.')
    elif int(hours) + int(minutes) + int(seconds) == 0:
        errors.append('Enter how long your run took.')

    return errors


# Show the logged-in user's runs (not everyone's)
@login_required
def run_list(request):
    runs = request.user.runs.all()

    return render(request, 'activities/run_list.html', {'runs': runs})


@login_required
def add_run(request):
    errors = []
    # Start the form with today's date and empty boxes
    title = ''
    date = today_date.today().isoformat()
    distance = ''
    hours = minutes = seconds = '0'
    notes = ''

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        date = request.POST.get('date', '').strip()
        distance = request.POST.get('distance', '').strip()
        # An empty time box counts as 0
        hours = request.POST.get('hours', '').strip() or '0'
        minutes = request.POST.get('minutes', '').strip() or '0'
        seconds = request.POST.get('seconds', '').strip() or '0'
        notes = request.POST.get('notes', '').strip()

        errors = check_run(date, distance, hours, minutes, seconds)

        if not errors:
            Run.objects.create(user=request.user, title=title, date=date, distance=distance,
                               hours=hours, minutes=minutes, seconds=seconds, notes=notes)

            membership = ChallengeMembership.objects.filter(user=request.user, completed_at__isnull=True).select_related('challenge')
            for membership in membership:
                challenge = membership.challenge
                runs = request.user.runs.filter(created_at__gte=membership.accepted_at, date__gte=challenge.start_date, date__lte=challenge.end_date)
                total_miles = runs.aggregate(total=Sum('distance'))['total'] or 0
                if total_miles >= challenge.goal_miles:
                    # Goal reached: finish the challenge and pay the reward once
                    membership.completed_at = timezone.now()
                    if not membership.reward_claimed:
                        request.user.tokens += challenge.token_reward
                        request.user.save(update_fields=['tokens'])
                        membership.reward_claimed = True
                    membership.save(update_fields=['completed_at', 'reward_claimed'])
            return redirect('run_list')

    # GET, or POST with errors: show the form and keep what they typed
    return render(request, 'activities/add_run.html', {
        'errors': errors,
        'title': title,
        'date': date,
        'distance': distance,
        'hours': hours,
        'minutes': minutes,
        'seconds': seconds,
        'notes': notes,
    })


@login_required
def edit_run(request, run_id):
    # user=request.user means you can only open your own runs (anyone else's gives a 404)
    run = get_object_or_404(Run, id=run_id, user=request.user)
    errors = []

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        date = request.POST.get('date', '').strip()
        distance = request.POST.get('distance', '').strip()
        hours = request.POST.get('hours', '').strip() or '0'
        minutes = request.POST.get('minutes', '').strip() or '0'
        seconds = request.POST.get('seconds', '').strip() or '0'
        notes = request.POST.get('notes', '').strip()

        errors = check_run(date, distance, hours, minutes, seconds)

        if not errors:
            run.title = title
            run.date = date
            run.distance = distance
            run.hours = hours
            run.minutes = minutes
            run.seconds = seconds
            run.notes = notes
            run.save()
            return redirect('run_list')
    else:
        # GET: fill the form with the run's current details
        title = run.title
        date = run.date.isoformat()  # the date box needs "YYYY-MM-DD"
        distance = run.distance
        hours = run.hours
        minutes = run.minutes
        seconds = run.seconds
        notes = run.notes

    return render(request, 'activities/edit_run.html', {
        'run': run,
        'errors': errors,
        'title': title,
        'date': date,
        'distance': distance,
        'hours': hours,
        'minutes': minutes,
        'seconds': seconds,
        'notes': notes,
    })


@login_required
def delete_run(request, run_id):
    run = get_object_or_404(Run, id=run_id, user=request.user)

    # GET: show an "are you sure?" page. POST: delete it.
    if request.method == 'POST':
        run.delete()
        return redirect('run_list')

    return render(request, 'activities/delete_run.html', {'run': run})