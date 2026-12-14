# Deployment

## Vercel hosting

### 1. Backend (`backend/` → `ojt-monitor-api`)

The Django backend is deployed to Vercel at `https://ojt-monitor-api.vercel.app` with **Root Directory** set to `backend`. Vercel detects Django from `manage.py`, uses Python 3.14 from `.python-version`, and collects static assets during the build.

Connected services & environment variables:

| Variable | Value |
| --- | --- |
| `SECRET_KEY` | Random Django signing key (encrypted) |
| `DATABASE_URL` / `DATABASE_URL_UNPOOLED` | Neon PostgreSQL (Singapore `sin1`) |
| `BLOB_READ_WRITE_TOKEN` | Vercel Blob store `ojt-monitor-media` (public, `sin1`) |
| `VERCEL_BLOB_ACCESS` | `public` |
| `CORS_ALLOW_ALL_ORIGINS` | `1` |
| `DB_SSL_REQUIRE` | `1` |

To run migrations against Neon Postgres from `backend/`:

```powershell
$env:DATABASE_URL="<DATABASE_URL_UNPOOLED>"
$env:DB_SSL_REQUIRE="1"
python manage.py migrate --noinput
```

### 2. Flutter Web App (`mobile/` → `ojt-monitor-web`)

The Flutter web app is deployed to Vercel at `https://ojt-monitor-web.vercel.app` with **Root Directory** set to `mobile`, using `mobile/vercel.json` and `mobile/scripts/vercel-build.sh`. Set `OJT_API_URL=https://ojt-monitor-api.vercel.app` in the Vercel project environment.

### 3. Android APK

Rebuild the release APK targeting the Vercel backend:

```powershell
cd mobile
flutter build apk --release --dart-define=OJT_API_URL=https://ojt-monitor-api.vercel.app
```

Vercel uses a 4 MiB app file upload limit to leave room for multipart overhead within its default 4.5 MB request limit. [Vercel Functions limits](https://vercel.com/docs/functions/limitations)

## Render

The repo includes `render.yaml` for a free web service + PostgreSQL.

1. Push this project to GitHub.
2. Open [Render Dashboard](https://dashboard.render.com/) → **New** → **Blueprint**.
3. Connect the GitHub repository and apply the Blueprint.
4. Wait for the first deploy. Render sets `DATABASE_URL` and `RENDER_EXTERNAL_HOSTNAME`.
5. Open `https://<your-service>.onrender.com/dashboard/` and sign in with `coordinator` / `Coord@12345`.
6. Point the Flutter app server address to `https://<your-service>.onrender.com`.

Notes:
- Free web services sleep after idle time; the first request can be slow.
- Uploaded media files on the free disk are ephemeral. Use Cloudinary/S3 for durable attachments later.
- Set `SEED_DEMO=0` in Render env vars if you do not want demo accounts refreshed on each deploy.
- Health check: `GET /healthz`
- Keep-alive booter: `.github/workflows/keep-alive.yml` pings `/healthz` every 10 minutes so the free service stays warm (less loading/spin-up wait). After deploy, set the GitHub repo variable `KEEP_ALIVE_URL` to `https://<your-service>.onrender.com`.

## Local demonstration

1. Create the virtual environment and install `backend/requirements.txt`.
2. Copy `backend/.env.example` to `backend/.env`.
3. Run `python manage.py migrate` and `python manage.py seed_demo`.
4. Start the API with `python manage.py runserver`.
5. Start the Flutter app with `flutter run -d windows`, or an Android emulator.

Media uploads are stored in `backend/media`. Django serves them while `DEBUG=1`.

## PostgreSQL

The project root `docker-compose.yml` publishes PostgreSQL 16 on port 5432:

```powershell
docker compose up -d
```

Then set these values in `backend/.env` and migrate again:

```text
DB_ENGINE=postgresql
POSTGRES_DB=ojtmonitor
POSTGRES_USER=ojtmonitor
POSTGRES_PASSWORD=ojtmonitor
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

Without Docker, create the same database and user in a PostgreSQL 16 server and use that host. Run `python manage.py migrate` and `python manage.py seed_demo` against it. The schema is produced by the migrations in each Django app.

This workstation does not have Docker or a PostgreSQL client installed, so the checked local configuration uses SQLite. Switching `DB_ENGINE` does not require model changes.

## Windows application server

For a longer-running process than the development server:

```powershell
python manage.py collectstatic --noinput
waitress-serve --listen=127.0.0.1:8000 config.wsgi:application
```

Before that, set `DEBUG=0`, replace `SECRET_KEY`, and set `ALLOWED_HOSTS` to the real host names. Put the media and static directories behind the same host. Keep `DB_ENGINE=postgresql` for a shared deployment.

## Mobile build

For local Android testing, run `flutter run` with a connected Android device or emulator. The emulator defaults to `http://10.0.2.2:8000`. On a physical phone, use the development computer's LAN address, bind Django to `0.0.0.0:8000`, and include that host in `ALLOWED_HOSTS`.

Android release builds require an HTTPS API. Run `python manage.py migrate` on the deployed backend to install the refresh-token blacklist tables before testing sign-out. Replace the example URL below with the deployment URL. The sign-in screen also supports entering the HTTPS address under **Server**.

```powershell
cd mobile
flutter build apk --release --dart-define=OJT_API_URL=https://ojt.example.com
adb install -r build/app/outputs/flutter-apk/app-release.apk
```

The current Android Gradle configuration uses the debug signing key for the installable release-mode APK. Configure a release signing key before distribution.

On the installed APK, sign in as an intern, submit attendance, then sign out. Sign in as the assigned supervisor, approve the entry, and confirm the updated hours appear for the intern. Repeat on compact and larger Android screens. For an offline check, disconnect the device, attempt to refresh data, reconnect, and retry.

## Demonstration path

1. Sign in to http://127.0.0.1:8000/dashboard/ as `coordinator`.
2. Open an intern in the Flutter app as `intern.ana` and submit attendance.
3. Sign in as `supervisor.maria` and approve it.
4. Refresh the dashboard. The approved hours appear in the progress table and in the attendance report.
