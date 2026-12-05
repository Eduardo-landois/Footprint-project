<<<<<<< HEAD
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.views import is_admin
from .models import Challenge

User = get_user_model()


def is_organizer(user):
    # Who can create challenges: the Organizer role, or an admin
    return user.role == User.Role.ORGANIZER or is_admin(user)


def can_edit(user, challenge):
    # Admins can edit any challenge. Organizers can only edit the ones they made.
    return is_admin(user) or (is_organizer(user) and challenge.creator == user)


def has_ended(challenge):
    # localdate is today's date in our time zone (TIME_ZONE in settings.py).
    # The end date itself still counts as open.
    return challenge.end_date < timezone.localdate()


def check_challenge(title, goal_miles, start_date, end_date):
    # Returns a list of error messages (empty list = everything is fine).
    errors = []

    if not title:
        errors.append('Title is required.')
    elif len(title) > 100:
        errors.append('Title must be 100 characters or less.')

    try:
        if not 1 <= float(goal_miles) <= 9999:
            errors.append('Goal must be between 1 and 9999 miles.')
    except ValueError:
        errors.append('Enter the goal as a number, like 50.')

    # fromisoformat turns "2026-11-30" into a real date, so we can compare them
    try:
        if date.fromisoformat(end_date) < date.fromisoformat(start_date):
            errors.append("The end date can't be before the start date.")
    except ValueError:
        errors.append('Pick a start date and an end date.')

    return errors

def get_standings(challenge):
    # One row per member: their miles inside the challenge dates, ranked high to low.
    standings = []
    for member in challenge.members.all():
        # Only runs dated from the start to the end of the challenge count
        runs = member.runs.filter(date__gte=challenge.start_date, date__lte=challenge.end_date)
        # Add up the distances. If they have no runs, the total is None, so use 0 instead.
        miles = runs.aggregate(total=Sum('distance'))['total'] or Decimal('0')
        percent = 0
        if challenge.goal_miles:
            percent = min(100, int(miles * 100 / challenge.goal_miles))
        standings.append({
            'user': member,
            'miles': miles,
            'percent': percent,
            'reached_goal': miles >= challenge.goal_miles,
        })
    # Most miles first. Ties are sorted by username so the order is stable.
    standings.sort(key=lambda row: (-row['miles'], row['user'].username))
    return standings

# Show every challenge (not just the ones you joined)
@login_required
def challenge_list(request):
    challenges = Challenge.objects.all()

    return render(request, 'challenges/challenge_list.html', {
        'challenges': challenges,
        'can_create': is_organizer(request.user),  # shows or hides the button
    })


# Show one challenge and who joined it
@login_required
def challenge_detail(request, challenge_id):
    challenge = get_object_or_404(Challenge, id=challenge_id)
    members = challenge.members.all().order_by('username')

    return render(request, 'challenges/challenge_detail.html', {
        'challenge': challenge,
        'members': members,
        'can_edit': can_edit(request.user, challenge),  # shows or hides the buttons
        'joined': request.user in members,  # picks the Join or the Leave button
        'ended': has_ended(challenge),
        'standings': get_standings(challenge),
    })


@login_required
def add_challenge(request):
    # Hiding the button isn't enough: anyone could type the URL
    if not is_organizer(request.user):
        return HttpResponseForbidden("Only organizers can create challenges.")

    errors = []
    title = ''
    description = ''
    goal_miles = ''
    start_date = ''
    end_date = ''

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        goal_miles = request.POST.get('goal_miles', '').strip()
        start_date = request.POST.get('start_date', '').strip()
        end_date = request.POST.get('end_date', '').strip()

        errors = check_challenge(title, goal_miles, start_date, end_date)

        if not errors:
            challenge = Challenge.objects.create(creator=request.user, title=title, description=description,
                                                 goal_miles=goal_miles, start_date=start_date, end_date=end_date)
            return redirect('challenge_detail', challenge_id=challenge.id)

    # GET, or POST with errors: show the form and keep what they typed
    return render(request, 'challenges/add_challenge.html', {
        'errors': errors,
        'title': title,
        'description': description,
        'goal_miles': goal_miles,
        'start_date': start_date,
        'end_date': end_date,
    })


@login_required
def edit_challenge(request, challenge_id):
    challenge = get_object_or_404(Challenge, id=challenge_id)

    if not can_edit(request.user, challenge):
        return HttpResponseForbidden("You can't edit this challenge.")

    errors = []

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        goal_miles = request.POST.get('goal_miles', '').strip()
        start_date = request.POST.get('start_date', '').strip()
        end_date = request.POST.get('end_date', '').strip()

        errors = check_challenge(title, goal_miles, start_date, end_date)

        if not errors:
            challenge.title = title
            challenge.description = description
            challenge.goal_miles = goal_miles
            challenge.start_date = start_date
            challenge.end_date = end_date
            challenge.save()
            return redirect('challenge_detail', challenge_id=challenge.id)
    else:
        # GET: fill the form with the challenge's current details
        title = challenge.title
        description = challenge.description
        goal_miles = challenge.goal_miles
        start_date = challenge.start_date.isoformat()  # the date box needs "YYYY-MM-DD"
        end_date = challenge.end_date.isoformat()

    return render(request, 'challenges/edit_challenge.html', {
        'challenge': challenge,
        'errors': errors,
        'title': title,
        'description': description,
        'goal_miles': goal_miles,
        'start_date': start_date,
        'end_date': end_date,
    })


@login_required
def delete_challenge(request, challenge_id):
    challenge = get_object_or_404(Challenge, id=challenge_id)

    if not can_edit(request.user, challenge):
        return HttpResponseForbidden("You can't delete this challenge.")

    # GET: show an "are you sure?" page. POST: delete it.
    if request.method == 'POST':
        challenge.delete()
        return redirect('challenge_list')

    return render(request, 'challenges/delete_challenge.html', {'challenge': challenge})


# Join and leave change the database, so they only work with POST
@login_required
def join_challenge(request, challenge_id):
    challenge = get_object_or_404(Challenge, id=challenge_id)

    if request.method == 'POST' and not has_ended(challenge):
        # add() does nothing if they already joined, so no one is listed twice
        challenge.members.add(request.user)

    return redirect('challenge_detail', challenge_id=challenge.id)


@login_required
def leave_challenge(request, challenge_id):
    challenge = get_object_or_404(Challenge, id=challenge_id)

    if request.method == 'POST':
        challenge.members.remove(request.user)

    return redirect('challenge_detail', challenge_id=challenge.id)
=======
from django.shortcuts import render
from activities.models import Run 
from django.contrib.auth import get_user_model

User = get_user_model()

def quest_board(request):

    print("QUEST BOARD IS RUNNING")

    runs = request.user.runs.all()
    total_distance = sum(run.distance for run in runs)


    other_user = User.objects.exclude(id=request.user.id).first()

    print("current user:", request.user.username)
    print("Current user id:", request.user.id)
    print("all users: ", User.objects.all())
    print("Other user:")

    if other_user:
        # other_runs =Run.objects.filter(user=other_user)
        other_runs = other_user.runs.all()
        other_total_distance = sum(run.distance for run in other_runs)
    else: 
        other_total_distance = 0


    return render(request, 'home.html', {'total_distance': total_distance, 
                'other_total_distance': other_total_distance, 'other_user': other_user, 'runs': runs, 'other_runs': other_runs})


# def community_runs(request):
#     # Show all runs, not just the logged-in user's
#     my_runs = Run.objects.filter(user=request.user)

#     other_runs = Run.objects.exclude(user=request.user)

#     return render(request, 'activities/home.html', {'my_runs': my_runs, 'other_runs': other_runs})
>>>>>>> clean-save-before-merge
