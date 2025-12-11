# Super Fitness Tracker

A lightweight Flask application for tracking workouts and setting daily and weekly goals.

## Features
- User registration and login
- Create and view workouts with activity, duration, and date
- Set daily time and weekly frequency goals
- Dashboard progress for today and the current week

## Getting started
1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. (Optional) export a secret key and database URL to keep sessions secure and choose your database location:
   ```bash
   export SUPER_SECRET_KEY="replace-me"
   # Defaults to sqlite:///super.db when unset
   export SUPER_DATABASE_URL="sqlite:////full/path/to/super.db"
   ```

3. Run the app:
   ```bash
   flask --app app.py run
   ```
4. Open http://127.0.0.1:5000 and register a new account.

The SQLite database (`super.db`) is created automatically on first run.

## What to do next
- **Set a secret key**: export `SUPER_SECRET_KEY` in your shell before running the server for stronger session security. You can also point `SUPER_DATABASE_URL` to a custom SQLite file if you prefer not to use the default `super.db` path.
- **Create your goals**: visit the Goals page to set daily minutes and weekly days targets—this drives the progress widgets on the dashboard.
- **Log workouts**: add workouts with the activity name, duration, and date. The dashboard highlights today's minutes and totals for the current week.
- **Track progress**: the dashboard shows how many minutes you've logged today, total minutes this week, and on how many distinct days you worked out compared to your goals.
- **Reset your password**: not supported yet; if you forget it, create a new account with a different email.
