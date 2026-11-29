# Smart Healthcare Dashboard: ML-Powered Health Insights

A secure Django web app for tracking daily health habits: food, exercise, water, sleep and weight.
Each user gets their own private dashboard with interactive trend charts, machine-learning
predictions (Scikit-learn Random Forest) of BMI and health risk, and simple advice based on the last 7 days.

![Dashboard](docs/dashboard.png)

## Features

- **Accounts:** sign up, log in, log out. Every page needs a login and every user sees only their own data.
- **Interactive dashboard:** 7-day summary cards with progress toward daily goals, plus a chart you can switch
  between metrics and time ranges (30 days to all time), with tooltips and the healthy range drawn in.
- **Machine learning:** per-user Random Forest models predict BMI and a Low / Moderate / High health-risk level
  with a real confidence score. Models retrain automatically when your data changes.
- **Smart trends:** each habit is marked improving, stable or worsening by comparing this week with last week,
  taking into account which direction is healthy for that habit.
- **Advice:** short, practical tips based on your 7-day averages.
- **Easy input:** log a day by hand (with a live BMI preview), or import months of data from CSV or Excel.
  Every row is validated before anything is saved.
- **Records:** paginated table with a month filter and delete.
- **Reminders, dark mode and a mobile layout.**

![Predictions](docs/analysis.png)

## Security

The app was tested against a 20-point security checklist with 46 real attacks (all blocked):
login with rate limiting, per-user data isolation, CSRF protection, a strict Content-Security-Policy,
Subresource Integrity on CDN files, safe file uploads, hardened cookies and headers, and debug off by default.
See **[docs/SECURITY_REPORT.md](docs/SECURITY_REPORT.md)** for the full before/after report.

## Tech stack

Python · Django 6 · Pandas · NumPy · Scikit-learn · Chart.js · Bootstrap 5 · SQLite

## Run it locally

```bash
python -m venv venv
venv\Scripts\activate                 # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env                # macOS/Linux: cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/, click **Create an account**, then add a day or import a file.

To try it with the bundled 800-day sample file, sign up first and then run:

```bash
python manage.py load_sample_data --user <your-username>
```

### Settings (environment variables or `.env`)

| Variable | Meaning |
|---|---|
| `DJANGO_DEBUG` | `True` for local development. Off by default. |
| `DJANGO_SECRET_KEY` | Required when debug is off. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names. |
| `DJANGO_ADMIN_URL` | Address of the admin site (default `admin/`). |

## Tests

```bash
pip install -r requirements-dev.txt
python manage.py test           # 65 tests, about 91% coverage
python security/pentest.py      # attack script, see docs/SECURITY_REPORT.md
```

## Project structure

```
smarthealthcare/      Settings (security headers, CSP, cookies) and URLs
health/
  models.py           HealthRecord (one per user per day, BMI calculated on save)
  services/           Data access, analysis, ML models and file import (kept out of the views)
  views/              One file per page, plus login/sign-up
  security.py         Failed-login lock-out
  templates/          Pages and login/sign-up screens
  tests/              Unit and integration tests
static/               CSS and JavaScript (no inline scripts, so the CSP stays strict)
security/             Attack script and its results
desktop_version/      The earlier Tkinter desktop version (Windows only)
```

## Upgrading from the old single-user version

Run `python manage.py migrate`. Existing records are given to the first superuser, or to a new account
called `owner`. Set its password with `python manage.py changepassword owner`.

## Desktop version

`desktop_version/` holds the first version of this project, a Tkinter desktop app with Matplotlib charts.
It needs the packages in `desktop_version/requirements-desktop.txt` and runs on Windows only.

## Disclaimer

For general wellbeing and learning only. This app is not medical advice.

## License

MIT. See [LICENSE](LICENSE).
