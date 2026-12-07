from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from activities.models import Run
from django.db.models import Sum

from django.utils import timezone
from datetime import timedelta

from challenges.models import Challenge, ChallengeMembership

# Always get the user model this way, so it points at our custom accounts.User
User = get_user_model()

def is_admin(user):
    # Who can manage users: the Admin role, or a superuser
    # (createsuperuser makes Runners by default, so this lets that account in)
    return user.role == User.Role.ADMIN or user.is_superuser

# Home page: home.html shows different content for logged-in users
def home(request):
    total_distance = 0
    #default values #
    weekly_distance = 0
    weekly_speed = 0
    other_user = None
    runners = []
    other_weekly_distance = 0
    other_weekly_speed = 0

    total_tokens = 0


    
    if request.user.is_authenticated:  
        total_distance = request.user.runs.aggregate(total=Sum('distance'))['total'] or 0
        today = timezone.localdate()
        week_start = today - timezone.timedelta(days=today.weekday())
        weekly_runs = request.user.runs.filter(date__gte=week_start, date__lte=today)

        weekly_distance = sum(run.distance for run in weekly_runs)

        total_seconds = sum(run.hours * 3600 + run.minutes * 60 + run.seconds for run in weekly_runs)
        if total_seconds > 0:
            weekly_speed = float(weekly_distance) / (total_seconds / 3600)
        # The runner this user picked to race (None until they pick one)
        other_user = request.user.quest_friend
        # Everyone else, for the "pick a runner" dropdown
        runners = User.objects.exclude(id=request.user.id).order_by('username')
        if other_user:
            other_runs = other_user.runs.filter(date__gte=week_start, date__lte=today)
            other_weekly_distance = sum(run.distance for run in other_runs)
            other_seconds = sum(run.hours * 3600 + run.minutes * 60 + run.seconds for run in other_runs)
            if other_seconds > 0:
                other_weekly_speed = float(other_weekly_distance) / (other_seconds / 3600)

        # total_tokens = Challenge.objects.aggregate(total=Sum('token_reward'))['total'] or 0
        total_tokens = ChallengeMembership.objects.filter(user=request.user, completed_at__isnull=False).aggregate(total=Sum('challenge__token_reward'))['total'] or 0
     
    return render(request, 'home.html', {'total_distance': total_distance, 'weekly_distance': weekly_distance,
                                          'weekly_speed': weekly_speed, 'other_user': other_user, 'runners': runners,
                                          'other_weekly_distance': other_weekly_distance,
                                            'other_weekly_speed': other_weekly_speed, 'total_tokens': total_tokens})


@login_required
def choose_quest_friend(request):
    # The Quest Board dropdown on the home page posts here
    if request.method == 'POST':
        friend_id = request.POST.get('friend', '').strip()
        friend = None
        if friend_id.isdigit():
            # exclude(...) so you can't pick yourself
            friend = User.objects.filter(id=friend_id).exclude(id=request.user.id).first()
        # friend is None if "No one" was picked (or the id wasn't a real runner)
        request.user.quest_friend = friend
        request.user.save()

    return redirect('home')


def signup(request):
    errors = []
    username = ''
    email = ''

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        # Passwords are not stripped: spaces can be part of a password
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        if not username:
            errors.append('Username is required.')
        elif User.objects.filter(username=username).exists():
            errors.append('That username is already taken.')

        if '@' not in email:
            errors.append('Enter a valid email address.')

        if password1 != password2:
            errors.append("The two passwords don't match.")
        else:
            # Django's password rules (min length, not too common, not all numbers)
            try:
                validate_password(password1)
            except ValidationError as e:
                errors.extend(e.messages)

        if not errors:
            # create_user saves the password hashed; role defaults to Runner
            user = User.objects.create_user(username=username, email=email, password=password1)
            login(request, user)
            return redirect('home')

    # GET, or POST with errors: show the form again and keep what they typed
    return render(request, 'accounts/signup.html', {
        'errors': errors,
        'username': username,
        'email': email,
    })


@login_required
def profile(request):
    # The template reads the logged-in user from {{ user }}
    return render(request, 'accounts/profile.html')


@login_required
def edit_profile(request):
    errors = []

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()

        if '@' not in email:
            errors.append('Enter a valid email address.')

        if not errors:
            user = request.user
            user.first_name = first_name
            user.last_name = last_name
            user.email = email
            user.save()
            return redirect('profile')
    else:
        # GET: fill the form with the user's current details
        first_name = request.user.first_name
        last_name = request.user.last_name
        email = request.user.email

    return render(request, 'accounts/edit_profile.html', {
        'errors': errors,
        'first_name': first_name,
        'last_name': last_name,
        'email': email,
    })


@login_required
def user_list(request):
    if not is_admin(request.user):
        return HttpResponseForbidden("Only admins can manage users.")

    users = User.objects.all().order_by('username')
    return render(request, 'accounts/user_list.html', {
        'users': users,
        'roles': User.Role.choices,  # [('runner', 'Runner'), ...] for the dropdown
    })


@login_required
def change_role(request, user_id):
    if not is_admin(request.user):
        return HttpResponseForbidden("Only admins can manage users.")

    if request.method == 'POST':
        member = get_object_or_404(User, id=user_id)
        new_role = request.POST.get('role', '').strip()
        # Only accept real roles, and don't let admins change their own
        # role (they could lock themselves out of this page)
        if new_role in User.Role.values and member != request.user:
            member.role = new_role
            member.save()

    return redirect('user_list')


@login_required
def delete_account(request):
    # GET: show a "are you sure?" page
    # POST: log the user out first, then delete their account
    if request.method == 'POST':
        user = request.user
        logout(request)
        user.delete()
        return redirect('home')

    return render(request, 'accounts/delete_account.html')
