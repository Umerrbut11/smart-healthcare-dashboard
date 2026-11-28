# Smart Healthcare Dashboard

A Django web app for tracking daily health habits: food, exercise, water, sleep and weight.
It charts each metric over time, spots trends, predicts BMI and a health-risk level with
machine learning (Scikit-learn Random Forest), and gives simple advice based on the latest entry.

![Dashboard](docs/dashboard.png)

## Features

- **Daily entry and import:** add a day by hand, or import many days at once from a CSV or Excel file.
- **Dashboard:** interactive Chart.js line charts for each metric, with checkboxes to pick which ones to show.
- **Analysis:** trend for each metric (improving, stable or worsening, using a 3-day moving average),
  predicted BMI, and a Low / Moderate / High health-risk level.
- **Machine learning:** two Random Forest models, one for BMI and one for risk. They are trained
  from the stored records on first run and saved with joblib, so later page loads are fast.
- **Advice:** short, practical tips based on BMI, calories, exercise, water and sleep.
- **Reminders:** a daily reminder time with optional sound, saved per browser session.
- **Database page:** view and delete stored records.
- **Light and dark theme.**

![Analysis](docs/analysis.png)

## Tech stack

Python · Django · Pandas · NumPy · Scikit-learn · joblib · Chart.js · Bootstrap 5 · SQLite

## Project structure

```
smarthealthcare/      Django project settings and URLs
health/
  models.py           HealthRecord model (BMI is calculated automatically on save)
  services/           Data, analysis and machine learning code (kept separate from views)
  views/              One file per page
  templates/health/   HTML templates
  management/commands load_sample_data / clear_health_data
static/css/           Styles
desktop_version/      The earlier Tkinter desktop version of the same idea (Matplotlib charts)
health_dashboard_800rows.csv   Sample data (800 days) for trying the app
```

## Run it locally

```bash
python -m venv venv
venv\Scripts\activate            # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py load_sample_data   # optional: loads the 800-day sample file
python manage.py runserver
```

Open http://127.0.0.1:8000/.

Settings can be changed with environment variables: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`
and `DJANGO_ALLOWED_HOSTS`. This is a single-user app meant to run on your own computer;
it has no login.

## Tests

```bash
python manage.py test
```

The tests cover the BMI formula, trend detection, risk labelling and that every page loads.

## Desktop version

`desktop_version/` holds the first version of this project, a Tkinter desktop app with
Matplotlib charts. It needs extra packages (`tkcalendar`, `mplcursors`) and uses Windows
sounds, so it runs on Windows only. The Django app replaces it.

## License

MIT. See [LICENSE](LICENSE).
