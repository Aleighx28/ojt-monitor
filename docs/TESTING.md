# Testing

Run the suite from `backend` with the project virtual environment:

```powershell
python manage.py test
```

The tests create a throwaway database for the engine in `.env` and delete it afterward. With the default SQLite setting, no database server is required. After switching to PostgreSQL, the same command needs permission to create a database.

## What is covered

| Area | Tests |
| --- | --- |
| Rendered hours | 08:00–17:00 is 9.00, half hours are kept, one minute rounds to 0.02, 12.00 is allowed, reversed times and more than 12 hours are rejected |
| Authentication | Anonymous requests are rejected, JWT login returns the role, and `/api/auth/me/` returns the intern profile |
| Authorization | An intern cannot create an organization or validate their own records. A coordinator can create an organization and an intern. Another company's supervisor cannot see or approve the record |
| Placements | Supervisor and organization must match, an unapproved company is rejected, a second active placement is rejected, and required hours are copied from the profile |
| Attendance | Hours are stored by the server, coordinates must be a pair, approved hours count, rejected hours do not, a validated row cannot be edited, and a second row for the same day is rejected |
| Accomplishments | A PDF upload is stored, an executable is rejected, the intern cannot approve the report, the assigned supervisor can, and files cannot be added after approval |
| Evaluations | The five ratings are averaged and stored, a second final evaluation is rejected, and an intern or unassigned supervisor cannot file it |
| Reports | Monitoring is coordinator-only, missing submissions and progress are limited to the caller's interns, the dashboard renders, the progress CSV downloads, and an intern is turned away from the dashboard |

The latest local run is recorded in `testing-evidence.txt`.
