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
