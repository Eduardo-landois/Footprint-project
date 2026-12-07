# Footprint User Manual

Footprint is a social running app. You log your runs, join challenges, watch your progress on a stats dashboard, and see what other runners are up to in the feed.

## 1. Getting started

**Sign up.** Click **Sign up** in the top right and enter. Enter a username, an email address and a password (twice). The password has to meet the rules shown on the page. When it works, you're logged in automatically as a **Runner**.

**Log in and out.** Use **Log in**. When you're logged in, a **Log out** button takes its place.

## 2. The home page

Logged-out visitors see a short introduction with Sign up and Log in buttons.

When you're logged in, the home page greets you with your role and a **Log a run** button. Four number cards show your miles this week, your average speed this week, your all-time miles, and your tokens. If at least one other runner exists, the **Quest Board** compares your week with theirs. Below that, **Jump to** cards link to **My runs**, **Challenges**, **Feed**, **My stats** and **Profile** (admins also get **Manage users**).

The navigation bar at the top links to **Feed**, **My runs**, **My stats** and **Challenges**. Your username menu on the right holds **Profile**, **Manage users** (admins only) and **Log out**. On small screens, the links fold into a ☰ button.

## 3. Logging your runs

Open **My runs** to see every run you've logged. Only you can see this list.

**Log a run.** Click **Log a run** and fill in:

| Field | Rules |
|---|---|
| Title | Optional |
| Date | Required. Starts as today |
| Distance | Required. In miles, more than 0. Decimals are fine, for example 3.1 |
| Time | Hours, minutes and seconds. Minutes and seconds must be 59 or less, and the total time must be more than zero |
| Notes | Optional. Only you see them |

If something is wrong, the form tells you what to fix and keeps what you typed.

**Edit or delete a run.** Use the **Edit** and **Delete** buttons at the end of a row. Deleting asks you to confirm first.

## 4. Challenges

Open **Challenges** to see every challenge, with its goal, token reward, dates and how many runners have joined. Click **View challenge** for details.

**Join and leave.** On a challenge page, click **Join challenge** (or **Leave challenge** if you're already in). You can't join a challenge after its end date. The end date itself is still open.

**The leaderboard.** Each challenge page ranks its runners by miles, with a progress bar toward the goal, and a **Goal reached** badge for anyone who gets there. Your own row is highlighted. A run counts toward a challenge only if:

1. its date is between the challenge's start and end dates, and
2. you logged it **after** you joined.

**Creating challenges.** Organizers and admins see a **Create a challenge** button. A challenge needs:

- a title (up to 100 characters),
- a goal between 1 and 9999 miles,
- a token reward (a whole number), and
- a start date and an end date (the end can't be before the start).

A description is optional. Organizers can edit and delete only the challenges they created. Admins can edit and delete any challenge.

## 5. My stats

**My stats** turns your runs into numbers and charts:

- **Summary cards:** total miles, number of runs, longest run and average pace.
- **Miles per week:** a bar chart of the last 8 weeks (weeks start on Monday).
- **Pace trend:** a line chart of your last 10 runs. Higher on the chart means faster. It appears once you have at least two runs.
- **Personal records:** your longest run, fastest pace and best week.

With no runs logged, the page asks you to log your first run.

## 6. The feed

The **Feed** shows the 50 most recent runs from everyone: runner, date, title, distance, time and pace. Your own runs have an orange stripe. Run notes are never shown.

**Privacy.** Turn on **Hide my name in the feed** and click **Save**. Other people then see "Someone ran X miles!" instead of your name, and your run's title is hidden. You still see your own name. This applies to the feed only, and usernames still appear on challenge leaderboards.

## 7. Your profile and account

**My profile** shows your username, name, email, role and join date.

**Edit profile** lets you change your first name, last name and email (a valid email is required).

**Delete account** asks you to confirm, then permanently deletes your account and all your runs. This can't be undone. Challenges you created stay, without a creator.

## 8. Roles and administration

| Role | What they can do |
|---|---|
| Runner | Log runs, join challenges, use the stats page and the feed |
| Organizer | Everything a Runner can do, plus create challenges and edit or delete their own |
| Admin | Everything an Organizer can do, plus edit or delete any challenge and manage users |

Admins and superusers see **Manage users** in their username menu and as a card on the home page. It lists every user and lets you change a role from a dropdown and click **Save**. You can't change your own role, which stops admins from locking themselves out. Superusers can also use Django's admin site at `/admin`.

## 9. Troubleshooting

**My run isn't on the challenge leaderboard.** Check that the run's date falls inside the challenge dates, and that you logged it after clicking **Join challenge**.

**I can't see "Create a challenge."** Only Organizers and Admins can create challenges. Ask an admin to change your role in **Manage users**.

**The pace on my stats looks off.** Pace is total time divided by total miles, so a run with a wrong distance or time will skew it. Edit the run in **My runs**.