from decimal import Decimal
from datetime import timedelta


def run_seconds(run):
    # How long one run took, in seconds
    return run.hours * 3600 + run.minutes * 60 + run.seconds


def format_pace(total_seconds, miles):
    # Pace shown as minutes:seconds per mile, like "9:42".
    # Returns None if there is nothing to divide (no miles or no time).
    if not miles or total_seconds <= 0:
        return None
    seconds_per_mile = total_seconds / float(miles)
    minutes, seconds = divmod(round(seconds_per_mile), 60)
    return f'{minutes}:{seconds:02d}'


def summary(runs):
    # The four numbers shown at the top of the dashboard.
    # runs is a list of Run objects.
    total_miles = sum((run.distance for run in runs), Decimal('0'))
    total_seconds = sum(run_seconds(run) for run in runs)
    longest_run = max((run.distance for run in runs), default=Decimal('0'))

    return {
        'total_miles': total_miles,
        'run_count': len(runs),
        'longest_run': longest_run,
        'average_pace': format_pace(total_seconds, total_miles),
    }


def weekly_miles(runs, today, weeks=8):
    # Miles run in each of the last `weeks` weeks. Weeks start on Monday,
    # and each one is labelled with its Monday's date.
    this_monday = today - timedelta(days=today.weekday())
    first_monday = this_monday - timedelta(weeks=weeks - 1)

    # Start every week at 0 miles, so weeks with no runs still show up
    totals = {}
    for i in range(weeks):
        totals[first_monday + timedelta(weeks=i)] = Decimal('0')

    # Drop each run into the week it belongs to (runs outside the window are skipped)
    for run in runs:
        run_monday = run.date - timedelta(days=run.date.weekday())
        if run_monday in totals:
            totals[run_monday] += run.distance

    return [
        {'label': monday.strftime('%b %d'), 'miles': float(miles)}
        for monday, miles in totals.items()
    ]


def pace_trend(runs, count=10):
    # Pace in minutes per mile for the most recent `count` runs, oldest first.
    recent = sorted(runs, key=lambda run: (run.date, run.id))[-count:]
    points = []
    for run in recent:
        seconds = run_seconds(run)
        if seconds > 0 and run.distance > 0:
            points.append({
                'label': run.date.strftime('%b %d'),
                'pace': round(seconds / float(run.distance) / 60, 2),
            })
    return points


def personal_records(runs):
    # Longest run, fastest pace and best week across ALL runs.
    # Returns None if there are no runs yet.
    if not runs:
        return None

    longest = max(runs, key=lambda run: run.distance)

    # Only runs with a time and a distance can have a pace
    timed = [run for run in runs if run_seconds(run) > 0 and run.distance > 0]
    fastest = min(timed, key=lambda run: run_seconds(run) / float(run.distance), default=None)

    # Best week: add up the miles for each Monday-to-Sunday week, then find the biggest
    weeks = {}
    for run in runs:
        monday = run.date - timedelta(days=run.date.weekday())
        weeks[monday] = weeks.get(monday, Decimal('0')) + run.distance
    best_monday = max(weeks, key=weeks.get)

    return {
        'longest_distance': longest.distance,
        'longest_date': longest.date,
        'fastest_pace': format_pace(run_seconds(fastest), fastest.distance) if fastest else None,
        'fastest_date': fastest.date if fastest else None,
        'best_week_miles': weeks[best_monday],
        'best_week_start': best_monday,
    }