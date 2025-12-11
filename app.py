from datetime import date, datetime, timedelta
from functools import wraps
import os

from flask import (
    Flask,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SUPER_SECRET_KEY", "super-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "SUPER_DATABASE_URL", "sqlite:///super.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    workouts = db.relationship("Workout", backref="user", lazy=True)
    goals = db.relationship("Goal", backref="user", uselist=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class Workout(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    activity = db.Column(db.String(120), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    workout_date = db.Column(db.Date, nullable=False, default=date.today)


class Goal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True)
    daily_minutes = db.Column(db.Integer, nullable=False, default=30)
    days_per_week = db.Column(db.Integer, nullable=False, default=3)


with app.app_context():
    db.create_all()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("login"))
        return view(**kwargs)

    return wrapped_view


@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
    else:
        g.user = User.query.get(user_id)


def get_week_range(today: date):
    start = today - timedelta(days=today.weekday())
    end = start + timedelta(days=6)
    return start, end


def calculate_progress(user: User):
    today = date.today()
    start_week, end_week = get_week_range(today)

    today_minutes = (
        db.session.query(db.func.sum(Workout.duration_minutes))
        .filter_by(user_id=user.id, workout_date=today)
        .scalar()
        or 0
    )

    week_minutes = (
        db.session.query(db.func.sum(Workout.duration_minutes))
        .filter(Workout.user_id == user.id)
        .filter(Workout.workout_date.between(start_week, end_week))
        .scalar()
        or 0
    )

    unique_days = (
        db.session.query(db.func.count(db.func.distinct(Workout.workout_date)))
        .filter(Workout.user_id == user.id)
        .filter(Workout.workout_date.between(start_week, end_week))
        .scalar()
    )

    goal = user.goals
    daily_goal = goal.daily_minutes if goal else 0
    weekly_day_goal = goal.days_per_week if goal else 0

    return {
        "today_minutes": today_minutes,
        "daily_goal": daily_goal,
        "week_minutes": week_minutes,
        "weekly_minutes_goal": weekly_day_goal * daily_goal,
        "unique_days": unique_days,
        "weekly_day_goal": weekly_day_goal,
    }


@app.route("/")
@login_required
def dashboard():
    goals = g.user.goals
    progress = calculate_progress(g.user)
    recent_workouts = (
        Workout.query.filter_by(user_id=g.user.id)
        .order_by(Workout.workout_date.desc())
        .limit(5)
        .all()
    )
    return render_template(
        "dashboard.html",
        goals=goals,
        progress=progress,
        workouts=recent_workouts,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not email or not username or not password:
            error = "All fields are required."
        elif password != confirm:
            error = "Passwords do not match."
        elif len(password) < 8:
            error = "Password must be at least 8 characters long."
        elif User.query.filter((User.email == email) | (User.username == username)).first():
            error = "Email or username already in use."

        if error is None:
            user = User(email=email, username=username)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("Account created! Please sign in.", "success")
            return redirect(url_for("login"))

    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard"))

    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            error = "Invalid email or password."
        else:
            session.clear()
            session["user_id"] = user.id
            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    flash("Signed out successfully.", "success")
    return redirect(url_for("login"))


@app.route("/workouts/new", methods=["GET", "POST"])
@login_required
def create_workout():
    error = None
    if request.method == "POST":
        activity = request.form.get("activity", "").strip()
        duration = request.form.get("duration", "")
        workout_date_str = request.form.get("workout_date", "")

        try:
            duration = int(duration)
        except ValueError:
            duration = 0

        try:
            workout_date = datetime.strptime(workout_date_str, "%Y-%m-%d").date()
        except ValueError:
            workout_date = date.today()

        if not activity or duration <= 0:
            error = "Activity and duration are required."
        else:
            workout = Workout(
                user_id=g.user.id,
                activity=activity,
                duration_minutes=duration,
                workout_date=workout_date,
            )
            db.session.add(workout)
            db.session.commit()
            flash("Workout added!", "success")
            return redirect(url_for("dashboard"))

    return render_template("workout_form.html", error=error, date=date)


@app.route("/goals", methods=["GET", "POST"])
@login_required
def manage_goals():
    goals = g.user.goals
    error = None

    if request.method == "POST":
        daily_minutes = request.form.get("daily_minutes", "")
        days_per_week = request.form.get("days_per_week", "")

        try:
            daily_minutes = int(daily_minutes)
            days_per_week = int(days_per_week)
        except ValueError:
            daily_minutes = 0
            days_per_week = 0

        if daily_minutes <= 0 or days_per_week <= 0:
            error = "Please provide positive goals."
        else:
            if goals is None:
                goals = Goal(
                    user_id=g.user.id,
                    daily_minutes=daily_minutes,
                    days_per_week=days_per_week,
                )
                db.session.add(goals)
            else:
                goals.daily_minutes = daily_minutes
                goals.days_per_week = days_per_week
            db.session.commit()
            flash("Goals updated!", "success")
            return redirect(url_for("dashboard"))

    return render_template("goals.html", goals=goals, error=error)


@app.context_processor
def inject_user():
    return {"current_user": g.user}


if __name__ == "__main__":
    app.run(debug=True)
