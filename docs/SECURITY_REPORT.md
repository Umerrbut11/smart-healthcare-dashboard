# Security and Testing Report: Smart Healthcare Dashboard

**Date:** 29 November 2026
**Scope:** the Django web app in this repository (the Tkinter app in `desktop_version/` is a separate local program and was only reviewed for SQL injection).
**Method:** code review against a 20-point security checklist, then real attacks against a locally running copy, unit and integration tests, and automated scanners.

## Summary

| | Before | After |
|---|---|---|
| Attack script (`security/pentest.py`) | 29 of 46 blocked* | **46 of 46 blocked** |
| Automated tests | 7 | **65** (all pass) |
| Test coverage | not measured | **91%** |
| `bandit` security scan | not run | **0 issues** |
| `pip-audit` (known vulnerable packages) | not run | **0 found** |
| `manage.py check --deploy` | 6 warnings | **1 warning** (HSTS preload, a deliberate choice) |

\* The original version had **no login at all**: anyone who could reach the app could see and delete every record.
Some of its "blocked" results were only because a feature did not exist yet (for example, there was no
sign-up page to attack) or because the server was still stuck processing the 3 MB upload.

## The 20-point checklist

| # | Check | What was wrong before | What was done | How it was verified |
|---|---|---|---|---|
| 1 | Hide API keys | No API keys are used. | Nothing needed. | Code search. |
| 2 | Check env variables | `SECRET_KEY` had a hard-coded fallback that was also used in production. | The secret key must come from the environment when debug is off, or the app refuses to start. Added `.env` support and `.env.example`. | `check --deploy`; settings code. |
| 3 | Protect admin routes | Admin at the well-known `/admin/` with unlimited password guesses. | Admin address is configurable (`DJANGO_ADMIN_URL`); the admin login has the same lock-out as the main login. | Attacks U4, RL2; test `test_admin_login_is_also_limited`. |
| 4 | Proper authentication | **No login.** Every page and the delete button were open to anyone. | Added sign-up, login and logout. Every page requires login (Django `LoginRequiredMiddleware`). Logout is POST only. | Attacks A1–A8, R1, R3; tests in `AuthenticationTests`. |
| 5 | Check user access | One shared database: everyone saw and could delete everything. | Every record belongs to a user. Every query is filtered by the logged-in user, and delete looks a record up by **id and owner** (returns 404 otherwise). The ML models are trained per user. | Attacks U1–U3; tests in `UserAccessTests`. |
| 6 | Sanitize forms | No limits: negative calories, 30-hour sleep or height 0 were accepted; height 0 crashed the import and the raw Python error was shown; the theme switch changed state on a GET link. | Every field has a range (model validators + form). Future dates refused. The import checks file type, size (2 MB), rows (5,000) and every row before saving anything (all or nothing), and shows friendly errors with the row number. Theme switch is POST + CSRF. | Attacks C1, C2, UP1–UP7, X4; `test_import.py`, `EntryTests`. |
| 7 | Protect against XSS | Django escaping was on, but chart data was printed into an inline `<script>` with `|safe`. | All inline JavaScript moved to static files; data passed with `json_script`. A strict Content-Security-Policy blocks any injected script. | Attacks X1, X2; test `test_no_inline_scripts_in_pages`. |
| 8 | Rate limiting | None. | 5 wrong passwords for a username from one IP locks it for 15 minutes (the right password is refused too while locked); one IP is also limited across usernames. | Attacks RL1, RL2; `RateLimitTests`. |
| 9 | Secure API endpoints | `/api/chart-data/` was public. | Requires login, returns only the user's data, accepts only known metric names. | Attacks A2, U2, U5. |
| 10 | CORS settings | No CORS headers (correct). | Kept that way: no other website can read the API. | Attack CO1; test `test_no_cors_header`. |
| 11 | Security headers | Only the Django defaults; no CSP; cookies not hardened. | `X-Frame-Options: DENY`, CSP (`default-src 'self'`, no `unsafe-inline` or `unsafe-eval`), `nosniff`, `Referrer-Policy`, HttpOnly + SameSite cookies, and in production Secure cookies, HTTPS redirect and HSTS. CDN files are pinned with Subresource Integrity hashes. | Attacks H1–H4; `HeaderTests`. |
| 12 | Turn off debug mode | Debug was **on by default**. | Debug is off unless `DJANGO_DEBUG=True` is set. | Attack D1; `check --deploy`. |
| 13 | Update dependencies | Unpinned (`>=`) requirements. | Version ranges with tested lower bounds. | `pip-audit`: 0 vulnerabilities. |
| 14 | Remove unused packages | `joblib` and `matplotlib` were required but only used by the desktop app. | Moved to `desktop_version/requirements-desktop.txt`. | `requirements.txt`. |
| 15 | Check for exposed files | — | Confirmed `.env`, the database, logs, models and `.git` are not served. The development static server refuses `..` path tricks. | Attacks F1–F8. |
| 16 | Secure the database | ORM only (good). Models were saved with `pickle` (joblib) and loaded from disk on every request. | Still ORM only, no raw SQL. Models now live in memory and are never loaded from pickle files, so a swapped file cannot run code. `UniqueConstraint(user, date)`. | Attack X3; `bandit`. |
| 17 | Hash passwords properly | No accounts existed. | Django PBKDF2-SHA256 hashing; minimum 10 characters, common and all-number passwords refused. | Attack P1; test `test_signup_logs_in_and_hashes_password`. |
| 18 | Check git for leaked secrets | — | Searched the full Git history for keys, passwords and `.env` files: none. `.env` and the test-credentials file are in `.gitignore`. | `git log -p` search. |
| 19 | Full security audit | — | This report: code review + 46 real attacks + scanners. | `security/pentest_results.json`. |
| 20 | "Make no mistakes" | — | Not something a prompt can promise, so every fix has an automated test that fails if the problem returns. | 65 tests, 91% coverage. |

## Bugs found and fixed (not only security)

1. **Wrong trend direction.** Any increase was called "Worsening", so more exercise or more water showed as worse. Trends now depend on the metric (more exercise = improving; food, sleep and BMI are judged against their healthy range) and compare the last 7 days with the 7 days before, instead of one noisy day.
2. **Harmful advice.** The advice page said things like "Exercise: trend increasing. Aim to decrease by 34 units per day" and "Sleep … increase by 1 units". Advice is now based on 7-day averages against clear targets (30+ min exercise, 2,000+ ml water, 7–9 h sleep) with real units.
3. **Fake confidence.** The "confidence" (for example "Moderate (6%)") was really the rounding error of a regression model. Risk now uses a `RandomForestClassifier`, and the confidence is the real class probability.
4. **Models never retrained.** Models were saved to disk once and reused forever, even after new data was added. They now retrain automatically when the user's data changes, and are cached otherwise.
5. **BMI chart missing.** The dashboard drew only 4 of the 5 metrics. Now all 5 can be charted.
6. **Only one record per date in the whole database.** Two people could not log the same day. Now it is one record per user per day, and saving a day again updates it.
7. **Error messages had no colour.** Django's `error` tag became `alert-error`, which Bootstrap does not style. Now mapped to `alert-danger`.
8. **Slow and unreadable records page.** It printed all 800 rows. Now paginated (25 per page) with a month filter.
9. **Height 0 crashed BMI.** `calculate_bmi` now refuses zero or negative height.

## User interface changes

- New login and sign-up pages.
- Dashboard: 7-day summary cards with progress toward each goal and a trend badge; one interactive chart with metric buttons, a time-range switch (30 days, 90 days, 1 year, all), hover tooltips, min/average/max, and dashed lines for the healthy range.
- Predictions: a risk ring that fills to the model's confidence, predicted vs. actual BMI, a snapshot of the latest day, and coloured trend tiles.
- Log data: live BMI preview while typing, weight and height pre-filled from the last entry, a file drop zone and a downloadable template CSV.
- Advice with coloured icons by level; reminders with a live countdown; working dark mode on every page; mobile menu.

## How to repeat the tests

```bash
pip install -r requirements-dev.txt
DJANGO_DEBUG=True python manage.py test                     # 65 tests
ruff check . && bandit -q -r health smarthealthcare -x health/tests
pip-audit -r requirements.txt

# Attack script (only against your own local copy)
python manage.py migrate
python manage.py shell < security/make_pen_env.py
DJANGO_DEBUG=False DJANGO_SECRET_KEY=local-test-key DJANGO_SECURE_COOKIES=False DJANGO_SSL_REDIRECT=False \
    python manage.py runserver 8200 --insecure
python security/pentest.py http://127.0.0.1:8200
```

## Remaining notes

- `SECURE_HSTS_PRELOAD` is off on purpose: preloading is hard to undo and only makes sense on a real domain.
- The login lock uses the in-memory cache, which is per process. With several server processes, use a shared cache such as Redis.
- The risk level is learned from a simple rule (calories, exercise, water, sleep, BMI). It is a learning project, not a medical tool, and the app says so on every page.
