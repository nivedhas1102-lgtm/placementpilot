# PlacementPilot 🎯
**A student placement-readiness and opportunity-matching dashboard.**

PlacementPilot helps students organize their skills, discover sample opportunities, understand skill gaps, track application stages, and monitor placement readiness.

## Features
- Student registration and secure password hashing
- Editable student profile and skills
- Rule-based job-to-skill matching with match percentages
- Missing-skill gap suggestions for each opportunity
- Application tracker: Saved → Applied → Assessment → Interview → Offer / Rejected
- Placement-readiness checklist and score
- SQLite database with demo opportunities
- Responsive dashboard UI

## Tech stack
Python · Flask · SQLite · HTML · CSS

## Run locally
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. In the terminal, run:

```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:
```cmd
.venv\Scripts\activate.bat
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Start the app:
```bash
python app.py
```

6. Open `http://127.0.0.1:5000` in your browser.

> If `python` is not recognized on Windows, try `py --version` and use `py -m venv .venv` and `py app.py`.

## How matching works
The demo uses transparent keyword overlap: matched required skills / total required skills × 100. It is a learning/demo score, not an automated hiring decision. Demo job listings are fictional sample data.

## Suggested next improvements
- Add CSV export for the application tracker
- Add recruiter/admin role and job creation
- Add tests with pytest
- Add resume upload and parsed-skill confirmation
- Deploy with a production WSGI server and environment-based secret key

## Project structure
```text
PlacementPilot/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── templates/
│   ├── base.html
│   ├── landing.html
│   ├── auth.html
│   ├── dashboard.html
│   ├── profile.html
│   ├── jobs.html
│   ├── tracker.html
│   └── readiness.html
└── static/
    └── style.css
```
