from django.shortcuts import render
from activities.models import Run 

def quest_board(request):

    runs = Run.objects.filter(user=request.user)
    total_distance = sum(Run.distance for run in runs)

    return render(request, 'home.html', {'total_distance': total_distance})
