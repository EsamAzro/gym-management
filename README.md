# gym-management
Gym management platform for members, memberships, trainers, classes, and daily operations.

## Local setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install django python-dotenv "psycopg[binary]"
python manage.py migrate
python manage.py runserver
```

The development database defaults to SQLite. Copy `.env.example` to `.env` and set `DB_ENGINE` to
`django.db.backends.postgresql` when you want to use PostgreSQL.
