# Student Internship and OJT Monitoring System

Interns file daily attendance and accomplishment reports from the Flutter app. Company supervisors validate those submissions and record evaluations. Internship coordinators and administrators manage partner organizations, placements, and reports in Django.

Location coordinates captured with attendance are supportive context for the reviewer. They are not treated as proof that the student was at the workplace.

## Roles

| Role | Where they work |
| --- | --- |
| Administrator | Django admin and coordinator dashboard |
| Coordinator | Django admin, dashboard, and management APIs |
| Intern | Flutter app |
| Company supervisor | Flutter app |

## Hosting on Vercel

Both the Django backend and the Flutter web app are hosted on Vercel:

- **Backend API & Coordinator Dashboard** (`backend/` → Vercel project `ojt-monitor-api`, Neon Postgres + Vercel Blob):
  - Dashboard: https://ojt-monitor-api.vercel.app/dashboard/
  - Admin: https://ojt-monitor-api.vercel.app/admin/
  - API docs: https://ojt-monitor-api.vercel.app/api/docs/
  - Health check: https://ojt-monitor-api.vercel.app/healthz
- **Flutter Web App** (`mobile/` → Vercel project `ojt-monitor-web`):
  - Web app: https://ojt-monitor-web.vercel.app/
- Demo coordinator login: `coordinator` / `Coord@12345`
- Mobile Android APK defaults to `https://ojt-monitor-api.vercel.app` (override with `--dart-define=OJT_API_URL=...`).

## Run the backend

From `backend` in PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

- Coordinator dashboard: http://127.0.0.1:8000/dashboard/
- Administration records: http://127.0.0.1:8000/admin/
- API reference: http://127.0.0.1:8000/api/docs/

The default database is SQLite so the project runs without extra software. PostgreSQL is the deployment database. Set `DB_ENGINE=postgresql` in `.env` after PostgreSQL is running. `docker-compose.yml` in the project root starts PostgreSQL 16 with database `ojtmonitor`, user `ojtmonitor`, and password `ojtmonitor`.

## Run the mobile app

From `mobile`:

```powershell
flutter pub get
flutter run -d windows
```

The sign-in screen stores the server address. Use `http://127.0.0.1:8000` on this computer and `http://10.0.2.2:8000` from an Android emulator. On a physical phone, use the computer's LAN address and run Django with `python manage.py runserver 0.0.0.0:8000`.

## Demonstration accounts

| Username | Password | Use |
| --- | --- | --- |
| admin | Admin@12345 | Django admin |
| coordinator | Coord@12345 | Dashboard and records |
| intern.ana | Intern@12345 | Active intern at Northwind Studio, with approved and pending submissions |
| intern.ben | Intern@12345 | Active intern at Luntian Agri Supplies, with a final evaluation |
| intern.cara | Intern@12345 | Placement is assigned but not yet active |
| supervisor.maria | Super@12345 | Northwind supervisor for Ana and Cara |
| supervisor.jose | Super@12345 | Luntian supervisor for Ben |

`python manage.py seed_demo` reloads these accounts and the sample attendance.

## What is included

- Role-based accounts, intern profiles, partner organizations, sites, and placements
- Daily attendance with server-side hour calculation and optional geolocation
- Daily accomplishments with PDF, image, and document uploads
- Supervisor approval of attendance and accomplishments
- Required, validated, and remaining hours
- Supervisor evaluations with an averaged overall rating
- Coordinator dashboard plus attendance, progress, evaluation, and missing-submission reports, including CSV downloads
- JWT-protected Django REST Framework APIs and OpenAPI docs
- API tests for authorization, hour calculation, validation, uploads, and reports

More detail is in `docs/DATABASE.md`, `docs/API.md`, `docs/DEPLOYMENT.md`, and `docs/TESTING.md`.
