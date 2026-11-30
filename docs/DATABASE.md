# Database

The application stores internship records in PostgreSQL when `DB_ENGINE=postgresql`. SQLite is available for local runs and automated tests. The tables and constraints are the same on both engines. Django creates them with `python manage.py migrate`.

Times are stored in `Asia/Manila`.

## Relationships

```mermaid
erDiagram
    USER ||--o| INTERN_PROFILE : has
    USER ||--o| SUPERVISOR_PROFILE : has
    ORGANIZATION ||--o{ SITE : has
    ORGANIZATION ||--o{ SUPERVISOR_PROFILE : employs
    INTERN_PROFILE ||--o{ PLACEMENT : assigned
    ORGANIZATION ||--o{ PLACEMENT : hosts
    SITE ||--o{ PLACEMENT : located
    SUPERVISOR_PROFILE ||--o{ PLACEMENT : supervises
    USER ||--o{ PLACEMENT : coordinates
    PLACEMENT ||--o{ ATTENDANCE : logs
    PLACEMENT ||--o{ ACCOMPLISHMENT : reports
    ACCOMPLISHMENT ||--o{ ATTACHMENT : includes
    PLACEMENT ||--o{ EVALUATION : receives
    SUPERVISOR_PROFILE ||--o{ EVALUATION : writes
```

## accounts_user

Custom user. `role` is one of `administrator`, `coordinator`, `intern`, or `supervisor`.

| Column | Notes |
| --- | --- |
| username, password, email, first_name, last_name | Django account fields |
| role | Required role used by the API and dashboard |
| phone | Optional contact number |
| is_staff, is_superuser, is_active | Administrator and coordinator accounts are staff so they can open Django admin |

## accounts_internprofile

One profile per intern user.

| Column | Notes |
| --- | --- |
| user_id | Unique link to the user |
| student_id | Unique school number |
| course, year_level, department | Academic profile. Year level is 1–5 |
| required_hours | Program requirement, decimal hours. Placements copy this when a coordinator does not enter a different number |
| phone, address | Optional contact fields |

## accounts_supervisorprofile

| Column | Notes |
| --- | --- |
| user_id | Unique link to the user |
| organization_id | Company the supervisor belongs to. Protected from deletion while a supervisor is assigned |
| position, phone | Job title and contact number |

## organizations_organization

| Column | Notes |
| --- | --- |
| name | Unique company name |
| industry, description, address | Profile |
| contact_person, contact_email, contact_phone | Company contact |
| is_approved | A student can be placed only when this is true |

## organizations_organizationsite

A company can have more than one site. Site name is unique within the company. Latitude and longitude are optional reference coordinates for the site, separate from attendance coordinates.

## placements_placement

| Column | Notes |
| --- | --- |
| intern_id, organization_id, supervisor_id | Required assignment. The supervisor must belong to the organization |
| site_id | Optional, and must belong to the same organization |
| coordinator_id | Coordinator or administrator responsible for the placement |
| start_date, end_date | End date cannot be before the start date |
| required_hours | Hours this assignment must complete |
| status | `pending`, `active`, `completed`, or `withdrawn`. An intern can have only one `active` placement |
| notes | Optional coordinator notes |

Deleting a placement is blocked while attendance, accomplishments, or evaluations still point at it.

## attendance_attendance

One row per placement per date.

| Column | Notes |
| --- | --- |
| date, time_in, time_out | Same-day record. Time out must be later than time in |
| hours | Calculated when the row is saved. Not typed by the client |
| latitude, longitude, location_accuracy | Optional. Both coordinates are required together. Supportive context only |
| intern_remarks | Note from the student |
| status | `pending`, `approved`, or `rejected`. Only `approved` hours count toward progress |
| supervisor_remarks, validated_by_id, validated_at | Filled by the validation action |

Daily hours cannot exceed 12.00. A 08:00 to 17:00 record is 9.00 hours. A 08:00 to 12:30 record is 4.50 hours.

## accomplishments_accomplishment

One daily report per placement per date.

| Column | Notes |
| --- | --- |
| date, activities, narrative | What the student did and a short narrative |
| status | `pending`, `approved`, or `rejected` |
| supervisor_remarks, validated_by_id, validated_at | Validation record |

## accomplishments_attachment

Files belong to one accomplishment. Allowed types are PDF, PNG, JPG, DOC, and DOCX, up to 5 MB. Files live under the media directory.

## evaluations_evaluation

| Column | Notes |
| --- | --- |
| placement_id, supervisor_id | The supervisor is always the placement's assigned supervisor |
| technical_skill, work_attitude, punctuality, communication, initiative | Integers from 1 to 5 |
| overall_rating | Average of the five ratings, stored with two decimal places |
| comments | Required narrative |
| final_assessment | `excellent`, `very_satisfactory`, `satisfactory`, `needs_improvement`, or `unsatisfactory` |
| is_final | At most one final evaluation per placement |
| submitted_at, updated_at | Record timestamps |

## Progress

Progress is not a stored table. Validated hours are the sum of `attendance_attendance.hours` where `status` is `approved`. Remaining hours are `required_hours - validated_hours`, and never below zero. The completion percentage uses those two numbers and stops at 100. Rejected and pending attendance do not add hours.
