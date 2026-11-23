# Database Structure & Design Rules

## 1. Database Architecture

The application uses two databases:

- **MySQL:** Authoritative relational database for users, roles, campus data and complaints.
- **MongoDB Atlas:** Stores complaint activity events only.

All database operations must pass through FastAPI. The frontend must never connect directly to either database.

## 2. MySQL Schema

The initial implementation contains 11 tables.

| Table | Purpose |
|---|---|
| `users` | User identity and authentication |
| `roles` | Available user roles |
| `user_roles` | User-role mapping |
| `students` | Student profiles |
| `staff` | Staff profiles |
| `locations` | Campus locations |
| `complaint_categories` | Complaint category lookup |
| `complaint_priorities` | Complaint priority lookup |
| `complaint_statuses` | Complaint status lookup |
| `complaints` | Authoritative complaint records |
| `complaint_assignments` | Complaint assignment history |

### Key Relationships

- `users` ↔ `roles`: Many-to-many through `user_roles`.
- `users` → `students`: One-to-one.
- `users` → `staff`: One-to-one.
- `students` → `complaints`: One-to-many.
- `complaints` → `complaint_assignments`: One-to-many.
- `staff` → `complaint_assignments`: One-to-many.
- Lookup tables (`categories`, `priorities`, `statuses`, `locations`) reference complaints through foreign keys.

### Complaint Attributes

The `complaints` table contains:

- `complaint_id` (PK)
- `created_by_student_id` (FK)
- `category_id` (FK)
- `priority_id` (FK)
- `status_id` (FK)
- `location_id` (FK)
- `title`
- `description`
- `created_at`
- `updated_at`
- `resolved_at` (nullable)

### Assignment History

`complaint_assignments` preserves every assignment.

- Each assignment references one complaint and one staff member.
- `assigned_by_user_id` identifies the assigning user.
- `assigned_at` records when assignment occurred.
- `unassigned_at` records when an assignment ended.
- A NULL `unassigned_at` indicates an active assignment.

Reassignment must preserve previous records.

## 3. MongoDB Atlas

Database: `smart_campus`

Collection: `complaint_activity`

Each document represents one complaint activity event.

Expected fields:

- `complaint_id`
- `event_type`
- `actor_user_id`
- `from_value` (optional)
- `to_value` (optional)
- `message` (optional)
- `created_at`

MongoDB does not store the authoritative complaint state, description, comments or attachments.

## 4. Design Rules (FMR)

1. Use lowercase `snake_case` for table names, column names and Python module names.
2. Use SQLAlchemy ORM for relational database operations.
3. Use Alembic for all schema creation and migrations.
4. Define primary keys, foreign keys, uniqueness and nullability explicitly.
5. Use foreign keys to enforce referential integrity.
6. Preserve assignment history; never overwrite previous assignments.
7. MySQL owns current complaint state; MongoDB stores historical activity.
8. Passwords must be stored as secure hashes, never plaintext.
9. Enforce authentication and authorization in FastAPI, not just the frontend.
10. Keep database credentials and secrets in environment variables.
11. Do not introduce additional tables or expand MongoDB scope without an explicit design decision.
12. Maintain compatibility with the larger Smart Campus architecture.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Relational DB | MySQL |
| NoSQL DB | MongoDB Atlas |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Backend | FastAPI |
| Frontend | React + Vite |
| Password hashing | Argon2id |
| Authentication | JWT |