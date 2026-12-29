# Habit tracker

A small REST API for habits, daily check-ins and streaks, built with Django 6 and
[django-ninja](https://django-ninja.dev). Everybody sees only their own habits.

## Run it

Needs [uv](https://docs.astral.sh/uv/), which also installs the right Python.

```bash
uv sync
cp .env.example .env          # then fill in SECRET_KEY, the command is in the file
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Sign in at <http://localhost:8000/admin/>, then try the API at <http://localhost:8000/api/docs>.

It uses a local SQLite file by default. For PostgreSQL, fill in the `POSTGRES_` lines in `.env`
and run `docker compose up -d` before `migrate`.

## API

| Request | What it does |
|---|---|
| `GET /api/habits` | Your habits; `?archived=true` for the archived ones |
| `POST /api/habits` | Add one: `name`, and optionally `cadence` (`daily`, `weekly`), `target_per_period`, `color`, `description` |
| `GET`, `PATCH`, `DELETE /api/habits/{id}` | Read, change or delete one |
| `GET /api/habits/{id}/checkins` | Its check-ins, newest first |
| `PUT /api/habits/{id}/checkins/{YYYY-MM-DD}` | Check in, or correct that day: `value`, `note` |
| `DELETE /api/habits/{id}/checkins/{YYYY-MM-DD}` | Undo a check-in |
| `GET /api/habits/{id}/stats` | Current and longest streak, and progress in this period |

Requests that change something need Django's CSRF token in the `X-CSRFToken` header.

## How streaks work

A period is a day, or a week from Monday. It counts once its check-ins add up to
`target_per_period`. The present period is still open, so not having done it *yet* does not end
a streak. The logic is one function without database access, in [`habits/streaks.py`](habits/streaks.py).

## Tests

```bash
uv run pytest
uv run ruff check .
```
