# Footprint
**Leave your mark.** A social running app where users log runs, join challenges, and compete on leaderboards. Built with Django for our Software Engineering I final project.


### Contributors (Project Members)
Eduardo Landois  
Norberto Pena III  
Ryan De La Garza<br/><br/>


## Features
**• Accounts & roles:** sign-up, login/logout, profile editing and account deletion. Roles are Runner, Challenge Organizer and Admin, and admins manage roles from the app  
**• Activity log:** create, view, edit, and delete runs, with input validation  
**• Challenges & leaderboards:** organizers create challenges with a goal, dates and a token reward. Runners join and leave, and see a ranked leaderboard with progress bars  
**• Stats dashboard:** total miles, runs, longest run and average pace, a weekly miles chart, a pace trend line and personal records  
**• Social feed:** recent runs from all users, with a privacy switch that hides your name  
**• Home page:** a dashboard with quick links and a weekly Quest Board  
**• Not built yet:** kudos and comments on the feed  
**• Stretch goals:** GPX upload with route maps, territory capture, GPS art contests  

**Tech stack:** Python 3.12+, Django 6.1, Bootstrap 5, Chart.js (stats charts), SQLite <br/><br/>

## Roles
| Role | Can do |
|---|---|
| Runner | Log runs, join challenges, view stats and the feed |
| Challenge Organizer | Everything a Runner can, plus create challenges and edit or delete their own |
| Admin | Everything an Organizer can, plus edit or delete any challenge and change users' roles |

`createsuperuser` makes a Runner who is treated as an admin. Use the **Manage users** page to give other accounts a role.


<br/><br/>

## Getting started

**Windows**
```
git clone https://github.com/Eduardo-landois/Footprint-project.git
cd Footprint-project
python -m venv virt
virt\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

**macOS / Linux**
```
git clone https://github.com/Eduardo-landois/Footprint-project.git
cd Footprint-project
python3 -m venv virt
source virt/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://localhost:8000/ in the browser (admin panel at `/admin`). After pulling new changes, run `python manage.py migrate`.

> The project uses a custom `User` model (`accounts.User`). Use `get_user_model()` instead of Django's default `User`.

<br/>

## Testing

Run all automated tests (115 tests covering accounts, activities, challenges, stats and the feed):

    python manage.py test


## Team workflow

• Never commit directly to `main`. Make a branch per issue, or new addition.  
• Open a pull request, and have a teammate review it before merging.  
• Before a PR: merge the latest `main`, make sure the tests pass, and commit any new migrations.  <br/><br/>


## Sprint plan
| Sprint | Goal | Status |
|---|---|---|
| 1 | Setup, custom user model, login/logout | Done |
| 2 | Sign-up, profiles, Activity CRUD | Done |
| 3 | Challenges | Done |
| 4 | Leaderboards | Done |
| 5 | Social feed | Done |
| 6 | Testing, user manual, final demo | User manual done. Testing done.|

## Documentation
- [User Stories](documents/Footprint-User-Stories.txt)
- [Prototype](documents/Footprint-MVP-Prototypes.pptx)
- [User Manual](documents/User-Manual.md)