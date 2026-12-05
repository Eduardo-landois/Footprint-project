from decimal import Decimal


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