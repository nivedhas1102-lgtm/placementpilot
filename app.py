from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os, json
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "placementpilot-dev-key-change-me")
DB = os.path.join(os.path.dirname(__file__), "placementpilot.db")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
          degree TEXT DEFAULT '', skills TEXT DEFAULT '', interests TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS jobs(
          id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
          company TEXT NOT NULL, location TEXT, job_type TEXT,
          description TEXT, skills TEXT, min_cgpa REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS applications(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
          job_id INTEGER NOT NULL, status TEXT DEFAULT 'Saved',
          created_at TEXT NOT NULL, UNIQUE(user_id, job_id),
          FOREIGN KEY(user_id) REFERENCES users(id),
          FOREIGN KEY(job_id) REFERENCES jobs(id)
        );
        """)
        if con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0:
            demo = [
              ("Python Developer Intern","NovaByte Labs","Remote","Internship","Build APIs, automate workflows and write clean Python code.","Python,Flask,SQL,Git",7.0),
              ("Frontend Developer","PixelCraft Studio","Chennai, India","Full-time","Create accessible responsive interfaces with modern JavaScript.","HTML,CSS,JavaScript,React,Git",7.5),
              ("Data Analyst Intern","InsightLoop","Bengaluru, India","Internship","Clean datasets, build dashboards and communicate insights.","Python,SQL,Excel,Power BI",7.0),
              ("Java Software Engineer","Aster Systems","Hyderabad, India","Full-time","Develop and test backend services using Java and relational databases.","Java,SQL,DSA,Git",8.0),
              ("QA Automation Intern","QualityNest","Remote","Internship","Design test cases and automate browser-based regression tests.","Python,Java,Testing,Selenium,Git",7.0),
              ("UI Developer Intern","BrightPixel","Coimbatore, India","Internship","Turn product requirements into polished user experiences.","HTML,CSS,JavaScript,Figma",7.0)
            ]
            con.executemany("INSERT INTO jobs(title,company,location,job_type,description,skills,min_cgpa) VALUES(?,?,?,?,?,?,?)", demo)

@app.context_processor
def inject():
    return {"current_year": datetime.now().year}

def current_user():
    if "user_id" not in session: return None
    with db() as con:
        return con.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()

@app.route("/")
def index():
    user = current_user()
    if not user: return render_template("landing.html")
    skills = [s.strip() for s in user["skills"].split(",") if s.strip()]
    with db() as con:
        jobs = con.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()
        apps = con.execute("""SELECT a.*, j.title, j.company FROM applications a
                              JOIN jobs j ON j.id=a.job_id WHERE a.user_id=? ORDER BY a.id DESC""",
                           (user["id"],)).fetchall()
    matches = []
    for job in jobs:
        required = {s.strip().lower() for s in job["skills"].split(",") if s.strip()}
        owned = {s.lower() for s in skills}
        matched = required & owned
        pct = round(len(matched) / len(required) * 100) if required else 0
        matches.append({"job": job, "pct": pct, "matched": sorted(matched),
                        "missing": sorted(required-owned)})
    matches.sort(key=lambda x: x["pct"], reverse=True)
    return render_template("dashboard.html", user=user, matches=matches, apps=apps,
                           skills=skills, top_match=matches[0] if matches else None)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name=request.form["name"].strip(); email=request.form["email"].strip().lower()
        password=request.form["password"]
        if len(password)<8:
            flash("Use a password with at least 8 characters.", "error")
            return redirect(url_for("register"))
        try:
            with db() as con:
                cur=con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                    (name,email,generate_password_hash(password)))
                session["user_id"]=cur.lastrowid
            flash("Your profile is ready. Add your skills to see job matches.", "success")
            return redirect(url_for("profile"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        with db() as con:
            user=con.execute("SELECT * FROM users WHERE email=?", (request.form["email"].strip().lower(),)).fetchone()
        if user and check_password_hash(user["password"],request.form["password"]):
            session["user_id"]=user["id"]; return redirect(url_for("index"))
        flash("Email or password is incorrect.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("index"))

@app.route("/profile", methods=["GET","POST"])
def profile():
    user=current_user()
    if not user: return redirect(url_for("login"))
    if request.method=="POST":
        with db() as con:
            con.execute("UPDATE users SET name=?,degree=?,skills=?,interests=? WHERE id=?",
                (request.form["name"].strip(),request.form["degree"].strip(),
                 request.form["skills"].strip(),request.form["interests"].strip(),user["id"]))
        flash("Profile updated successfully.", "success")
        return redirect(url_for("index"))
    return render_template("profile.html",user=user)

@app.route("/jobs")
def jobs():
    user=current_user()
    if not user: return redirect(url_for("login"))
    with db() as con:
        jobs=con.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()
        saved={r["job_id"] for r in con.execute("SELECT job_id FROM applications WHERE user_id=?",(user["id"],))}
    skills={s.strip().lower() for s in user["skills"].split(",") if s.strip()}
    rows=[]
    for job in jobs:
        req={s.strip().lower() for s in job["skills"].split(",") if s.strip()}
        rows.append({"job":job,"pct":round(len(req&skills)/len(req)*100) if req else 0,"saved":job["id"] in saved})
    rows.sort(key=lambda x:x["pct"],reverse=True)
    return render_template("jobs.html",rows=rows)

@app.route("/save/<int:job_id>", methods=["POST"])
def save_job(job_id):
    user=current_user()
    if not user: return redirect(url_for("login"))
    with db() as con:
        try:
            con.execute("INSERT INTO applications(user_id,job_id,status,created_at) VALUES(?,?,?,?)",
                (user["id"],job_id,"Saved",datetime.now().strftime("%d %b %Y")))
            flash("Opportunity added to your tracker.", "success")
        except sqlite3.IntegrityError:
            flash("This opportunity is already in your tracker.", "error")
    return redirect(request.referrer or url_for("jobs"))

@app.route("/tracker")
def tracker():
    user=current_user()
    if not user: return redirect(url_for("login"))
    with db() as con:
        rows=con.execute("""SELECT a.*,j.title,j.company FROM applications a JOIN jobs j ON j.id=a.job_id
                            WHERE a.user_id=? ORDER BY a.id DESC""",(user["id"],)).fetchall()
    return render_template("tracker.html",rows=rows)

@app.route("/status/<int:app_id>", methods=["POST"])
def update_status(app_id):
    user=current_user()
    if not user: return redirect(url_for("login"))
    status=request.form["status"]
    if status not in ["Saved","Applied","Assessment","Interview","Offer","Rejected"]: return redirect(url_for("tracker"))
    with db() as con:
        con.execute("UPDATE applications SET status=? WHERE id=? AND user_id=?",(status,app_id,user["id"]))
    flash("Application stage updated.", "success")
    return redirect(url_for("tracker"))

@app.route("/readiness")
def readiness():
    user=current_user()
    if not user: return redirect(url_for("login"))
    skills=[s.strip() for s in user["skills"].split(",") if s.strip()]
    checklist=[
      ("Profile completed",bool(user["degree"]),"Add your degree or course"),
      ("Technical skills added",len(skills)>=3,"List at least three skills"),
      ("Project evidence",any(x in user["interests"].lower() for x in ["project","github","portfolio"]),"Mention your projects or portfolio in interests"),
      ("Interview practice",any(x in user["interests"].lower() for x in ["interview","communication","aptitude"]),"Add interview or aptitude preparation to interests")
    ]
    score=round(sum(x[1] for x in checklist)/len(checklist)*100)
    return render_template("readiness.html",checklist=checklist,score=score)

if __name__=="__main__":
    init_db()
    app.run(debug=True)
