# API

All resource endpoints require `Authorization: Bearer <access>`. Obtain tokens from `POST /api/auth/token/` with JSON `username` and `password`. The response also includes `role` and `name`. Refresh an access token with `POST /api/auth/token/refresh/` and JSON `refresh`. Sign out with `POST /api/auth/logout/` and JSON `refresh` to revoke that refresh token. Issued access tokens expire on their configured schedule.

The interactive reference is `GET /api/docs/`. The OpenAPI schema is `GET /api/schema/`.

List endpoints use page-number pagination with 50 rows per page: `{ "count", "next", "previous", "results" }`.

## Who can do what

| Action | Administrator | Coordinator | Intern | Supervisor |
| --- | --- | --- | --- | --- |
| Manage organizations, sites, interns, supervisors, placements | Yes | Yes | No | No |
| Read own profile and placement | Yes | Yes | Own records | Assigned interns |
| File attendance and accomplishments | Yes | Yes | Own active placement | No |
| Validate attendance and accomplishments | Yes | Yes | No | Assigned interns |
| Submit an evaluation | Yes | No | No | Assigned interns |
| Monitoring summary | Yes | Yes | No | No |
| Progress, attendance, evaluation, and missing reports | All visible placements | All | Own | Assigned |

## Auth and profiles

- `GET /api/auth/me/` returns the user plus `intern_profile` or `supervisor_profile`.
- `GET/POST /api/interns/` and `GET/PATCH /api/interns/{id}/`. Creating an intern also creates the user account. Body fields: `username`, `password`, `first_name`, `last_name`, `email`, `student_id`, `course`, `year_level`, `department`, `required_hours`, `phone`, `address`.
- `GET/POST /api/supervisors/` and `GET/PATCH /api/supervisors/{id}/`. Create body adds `organization` and `position`.

## Organizations and placements

- `GET/POST /api/organizations/` and `GET/PATCH/DELETE /api/organizations/{id}/`.
- `GET/POST /api/sites/` and `GET/PATCH/DELETE /api/sites/{id}/`. Filter sites with `?organization=`.
- `GET/POST /api/placements/` and `GET/PATCH/DELETE /api/placements/{id}/`.
- `GET /api/placements/{id}/progress/` returns required, validated, and remaining hours, completion percentage, and approved and pending day counts.

Placement create example:

```json
{
  "intern": 1,
  "organization": 1,
  "site": 1,
  "supervisor": 1,
  "start_date": "2026-11-02",
  "end_date": "2027-02-27",
  "status": "active"
}
```

`required_hours` is copied from the intern profile when omitted. The organization must be approved, the supervisor must work there, and the intern cannot already have an active placement.

## Attendance

`GET/POST /api/attendance/` and `GET/PATCH /api/attendance/{id}/`.

```json
{
  "placement": 1,
  "date": "2026-11-19",
  "time_in": "08:00:00",
  "time_out": "16:00:00",
  "remarks": "Orientation",
  "latitude": "14.609100",
  "longitude": "121.022300"
}
```

An intern with exactly one active placement may omit `placement`. Hours are returned by the server and cannot be sent. Latitude and longitude must be sent together. A validated row can no longer be edited by the intern.

`POST /api/attendance/{id}/validate/`

```json
{ "status": "approved", "remarks": "Matched the department log." }
```

`status` is `approved` or `rejected`.

Filters: `placement`, `status`, `date_from`, `date_to`.

## Accomplishments

`GET/POST /api/accomplishments/` with `placement`, `date`, `activities`, and `narrative`.

`POST /api/accomplishments/{id}/attachments/` is multipart form data with a `file` field. PDF, PNG, JPG, DOC, and DOCX up to 5 MB are accepted. An intern can add files only while the report is pending.

`POST /api/accomplishments/{id}/validate/` uses the same decision body as attendance.

## Evaluations

`GET/POST /api/evaluations/` and `GET/PATCH /api/evaluations/{id}/`.

```json
{
  "placement": 1,
  "technical_skill": 5,
  "work_attitude": 4,
  "punctuality": 5,
  "communication": 4,
  "initiative": 2,
  "comments": "Careful with daily reports.",
  "final_assessment": "very_satisfactory",
  "is_final": true
}
```

Ratings are 1 to 5. `overall_rating` is calculated. A placement can have only one row with `is_final` true.

## Reports

- `GET /api/reports/monitoring/` for administrators and coordinators. Counts plus one progress row per placement.
- `GET /api/reports/progress/`
- `GET /api/reports/attendance/?date_from=2026-11-01&date_to=2026-11-19&status=approved`
- `GET /api/reports/evaluations/`
- `GET /api/reports/missing-submissions/`

Missing submissions count weekdays inside the active placement and the requested window that have no attendance row, and weekdays that have no accomplishment. The default window is the last 30 days.

The same reports are available to coordinators as HTML and CSV under `/dashboard/`.
