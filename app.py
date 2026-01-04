from flask import Flask, render_template, request, url_for, redirect
from flask_sqlalchemy import SQLAlchemy
from datetime import date, datetime, timedelta
from sqlalchemy import func

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///test.db"
db = SQLAlchemy(app)
app.jinja_env.globals.update(timedelta = timedelta)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    title = db.Column(db.String(200), nullable = False)
    course = db.Column(db.String(200), nullable = False)
    due_date = db.Column(db.Date, nullable = False)
    estimated_hours = db.Column(db.Integer, nullable = False)
    priority = db.Column(db.Integer, nullable = False, default = 2)
    done = db.Column(db.Boolean, default = False)

    def __repr__(self):
        return "<Task %r>" % self.id

def apply_sort(query, sort):
    if sort == "due":
        return query.order_by(Task.done, Task.due_date, Task.priority)
    elif sort == "course":
        return query.order_by(Task.done, Task.course, Task.due_date, Task.priority)
    elif sort == "priority":
        return query.order_by(Task.done, Task.priority, Task.due_date)
    elif sort == "hours":
        return query.order_by(Task.done, Task.estimated_hours, Task.due_date)

    return query.order_by(Task.done, Task.due_date, Task.priority)

@app.route("/", methods = ["GET", "POST"])
def index():
    sort = request.args.get("sort", "due")
    view = request.args.get("view", "index")
    today = date.today()

    if request.method == "POST":
        new_task = Task(title = request.form["title"],
                        course = request.form["course"],
                        due_date = datetime.strptime(request.form["due_date"], "%Y-%m-%d").date(),
                        estimated_hours = int(request.form["estimated_hours"]),
                        priority = int(request.form["priority"]))

        try:
            db.session.add(new_task)
            db.session.commit()
            return redirect(url_for(view, sort = sort, view = view))
        except:
            return 'There was an issue adding your task'

    tasks = apply_sort(Task.query, sort).all()

    return render_template("index.html", tasks = tasks, sort = sort, weekly_hours = weekly_total_hours(), today = today, view = view)

@app.route("/upcoming")
def upcoming():
    sort = request.args.get("sort", "due")
    today = date.today()
    week = today + timedelta(days = 7)
    base = Task.query.filter(Task.done == False, Task.due_date >= today, Task.due_date <= week)
    tasks = apply_sort(base, sort).all()

    return render_template(
        "index.html",
        tasks = tasks,
        sort = sort,
        weekly_hours = weekly_total_hours(),
        today = today,
        view = "upcoming"
    )

@app.route("/overdue")
def overdue():
    sort = request.args.get("sort", "due")
    today = date.today()
    base = Task.query.filter(Task.done == False, Task.due_date < today)
    tasks = apply_sort(base, sort).all()

    return render_template(
        "index.html",
        tasks = tasks,
        sort = sort,
        weekly_hours = weekly_total_hours(),
        today = today,
        view = "overdue"
    )

@app.route("/toggle/<int:id>", methods = ["POST"])
def toggle(id):
    sort = request.args.get("sort", "due")
    view = request.args.get("view", "index")
    task = Task.query.get_or_404(id)
    task.done = not task.done

    try:
        db.session.commit()
        return redirect(url_for(view, sort = sort, view = view))
    except:
        return "There was a problem updating completion status"

@app.route("/delete/<int:id>", methods = ["POST"])
def delete(id):
    sort = request.args.get("sort", "due")
    view = request.args.get("view", "index")
    task_to_delete = Task.query.get_or_404(id)

    try:
        db.session.delete(task_to_delete)
        db.session.commit()
        return redirect(url_for(view, sort = sort, view = view))
    except:
        return "There was a problem deleting that task"

@app.route("/update/<int:id>", methods = ["GET", "POST"])
def update(id):
    sort = request.args.get("sort", "due")
    view = request.args.get("view", "index")
    task = Task.query.get_or_404(id)

    if request.method == "POST":
        task.title = request.form["title"]
        task.course = request.form["course"]
        task.due_date = datetime.strptime(request.form["due_date"], "%Y-%m-%d").date()
        task.estimated_hours = int(request.form["estimated_hours"])
        task.priority = int(request.form["priority"])
        task.done = ("done" in request.form)

        try:
            db.session.commit()
            return redirect(url_for(view, sort = sort, view = view))
        except:
            return "There was an issue updating your task"

    return render_template("update.html", task = task, sort = sort, view = view)

def weekly_total_hours():
    today = date.today()
    start = today - timedelta(days = today.weekday())
    end = start + timedelta(days = 6)

    total = (
        db.session.query(func.coalesce(func.sum(Task.estimated_hours), 0)).filter(
            Task.done == False,
            Task.due_date >= start,
            Task.due_date <= end
        ).scalar()
    )

    return int(total)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
