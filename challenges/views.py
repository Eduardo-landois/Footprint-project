from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from accounts.views import is_admin
from .models import Challenge

User = get_user_model()


def is_organizer(user):
    # Who can create challenges: the Organizer role, or an admin
    return user.role == User.Role.ORGANIZER or is_admin(user)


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
