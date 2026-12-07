# Footprint UML Diagrams

These diagrams describe the code on `main`. Each one is an SVG image in `documents/uml/`, so it shows on GitHub and opens in any browser.

## 1. Class diagram
Shows the database models and how they link. The models are in `accounts`, `activities`, `challenges` and `feed`.

![Class diagram](uml/class-diagram.svg)

- **Deleting a user** removes their runs, memberships and feed preference. Their challenges stay, with no creator.
- **Challenge members** are stored in two places: the `members` many-to-many field, and `ChallengeMembership`. The membership table is the one used for the leaderboard and tokens, because it also records when someone joined and whether they earned the reward.
- **`quest_friend`** is the runner a user races on the home page Quest Board.

## 2. Use case diagram
Shows what each type of user can do.

![Use case diagram](uml/use-case-diagram.svg)

Planned features from the user stories, such as route publishing, events, GPX download and territory capture, are not shown because they aren't built yet.

## 3. Sequence diagram: logging a run
Shows what happens, in order, when a runner logs a run. This covers the token reward for finishing a challenge.

![Sequence diagram for logging a run](uml/sequence-log-run.svg)
