# Smart Campus Management System

A database-driven campus management application integrating student and staff services, complaint lifecycle management, campus navigation, and timetable-based route recommendations.

## 1. Project Overview

The **Smart Campus Management System** is a full-stack application designed to centralize essential campus operations through a unified web interface.

The system combines a relational database with a document-oriented database to support structured campus information and flexible activity tracking. It also integrates graph-based pathfinding and timetable-aware navigation to help students navigate between campus buildings.

The application is built around three primary principles:

- **Structured data management:** Maintain consistent student, staff, academic, and complaint records using a relational database.
- **Role-based campus services:** Provide different functionality to students, staff, and administrators.
- **Intelligent campus navigation:** Generate routes using a digitized campus graph and dynamically resolve destinations using a student's timetable.

### Key Features

- JWT-based authentication and role-based authorization.
- Student and staff registration.
- Student complaint submission and tracking.
- Staff complaint assignment, reassignment, and resolution.
- Complaint activity history using MongoDB.
- Campus map digitization and graph-based navigation.
- Turn-aware route calculation using a modified Dijkstra algorithm.
- Timetable management through courses, offerings, enrollments, and timetable slots.
- Automatic source and destination resolution based on the current or simulated time.
- Semester-aware timetable access.
- Interactive campus map with route overlays and turn-by-turn instructions.

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 19 |
| Frontend tooling | Vite |
| Routing | React Router |
| Backend | Python, FastAPI |
| ORM | SQLAlchemy |
| Relational database | MySQL |
| NoSQL database | MongoDB Atlas |
| Database migrations | Alembic |
| Authentication | JWT |
| Password hashing | Argon2 |
| API validation | Pydantic |
| Navigation algorithm | Turn-aware Dijkstra |
| Testing | Pytest |
| Database connectivity | PyMySQL, PyMongo |

### Architecture

The application follows a client-server architecture. All database operations are handled by the FastAPI backend; the frontend does not connect directly to either database.

```mermaid
flowchart TB
    subgraph CLIENT["Client Layer"]
        FE["React Frontend<br/>Student Dashboard<br/>Staff Dashboard<br/>Admin Dashboard<br/>Student Navigator<br/>Timetable Navigator"]
    end

    subgraph SERVER["Application Layer"]
        API["FastAPI Backend<br/>REST API"]
        AUTH["Authentication &<br/>Role-Based Authorization"]
        COMPLAINTS["Complaint Management"]
        NAV["Navigation Engine"]
        TIME["Timetable Resolver"]
    end

    subgraph DATABASES["Data Layer"]
        MYSQL[("MySQL<br/><br/>Users & Roles<br/>Students & Staff<br/>Complaints<br/>Campus Graph<br/>Courses & Timetables")]
        MONGO[("MongoDB Atlas<br/><br/>Complaint Activity Events")]
    end

    FE <-->|"REST API / JWT"| API

    API --> AUTH
    API --> COMPLAINTS
    API --> NAV
    API --> TIME

    AUTH <--> MYSQL
    COMPLAINTS <--> MYSQL
    COMPLAINTS --> MONGO
    NAV <--> MYSQL
    TIME <--> MYSQL

    classDef frontend fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef backend fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef database fill:#fef3c7,stroke:#d97706,color:#78350f

    class FE frontend
    class API,AUTH,COMPLAINTS,NAV,TIME backend
    class MYSQL,MONGO database
```

**Database responsibility:**

- MySQL is the authoritative store for structured relational records and current application state.
- MongoDB stores complaint activity events, providing a separate event-history mechanism.
- FastAPI coordinates interactions with both databases.

---

## 3. Application Modules

### 3.1 Authentication and Access Control

The authentication module manages user identity, registration, login, and access permissions.

**Implemented functionality:**

- Student and staff registration.
- Login using registered credentials.
- Password hashing using Argon2.
- JWT access-token generation and validation.
- Role-based authorization.
- Protected frontend routes.
- Backend authorization through reusable role dependencies.

The system supports three roles:

| Role | Access |
|---|---|
| STUDENT | Student dashboard, complaint submission, personal complaints, navigation and timetable services |
| STAFF | Staff dashboard, complaint queue, assignment and status management |
| ADMIN | Administrative access to complaint management and protected services |

Users and roles are connected through a many-to-many relationship, allowing the data model to support users with multiple roles.

### 3.2 Complaint Management System

The complaint module provides a structured workflow for reporting, assigning, tracking, and resolving campus complaints.

**Student functionality:**

- Submit complaints.
- Select complaint category and location.
- View submitted complaints.
- Retrieve complaint details.
- View complaint activity history.

**Staff and administrator functionality:**

- View the complaint queue.
- Filter complaints by status, priority, category, and assigned staff member.
- Assign and reassign complaints.
- Retrieve assignment history.
- Update complaint status.
- Resolve and reopen complaints through supported status transitions.
- Inspect complaint activity timelines.

**Complaint lifecycle:**

```text
Complaint Submitted
        │
        ▼
   Initial Priority
      Assigned
        │
        ▼
   Staff Assignment
        │
        ▼
    In Progress
        │
        ▼
     Resolved
        │
        ▼
 Reopened (if required)
```

Complaint records are stored in MySQL. Assignment records preserve the history of staff allocation rather than overwriting previous assignments.

Complaint activity events are separately recorded in MongoDB.

Examples of recorded events include:

- Complaint creation.
- Staff assignment and reassignment.
- Complaint status changes.

This separation allows the system to maintain authoritative complaint state in MySQL while keeping an event-oriented history in MongoDB.

### 3.3 Student Navigator — Manual Route Finder

The Student Navigator provides building-to-building navigation using a digitized representation of the campus map.

Unlike GPS-based navigation systems, the initial implementation uses manually selected starting and destination locations.

**Implemented functionality:**

- Retrieve active campus destinations.
- Select a starting location and destination.
- Calculate a route through the campus graph.
- Display the route over the original campus map.
- Generate turn-by-turn directions.
- Display route distance, turn count, and route stops.
- Highlight individual navigation instructions on the map.

#### Campus Graph Model

The campus is represented as a weighted graph.

| Entity | Purpose |
|---|---|
| CampusLocation | Represents a user-facing campus destination |
| NavigationNode | Represents junctions, entrances, bends, and endpoints |
| NavigationEdge | Represents a walkable connection between two nodes |
| LocationEntrance | Associates campus destinations with graph entrance nodes |

Node coordinates are normalized relative to the campus map image. They are used for graph geometry and route rendering, not as GPS coordinates.

#### Routing Algorithm

The routing engine uses a modified, turn-aware Dijkstra algorithm.

A conventional shortest-path algorithm minimizes the total distance. However, a route with fewer turns may be more convenient even if it is slightly longer.

The implemented cost function is:

\[
\text{Route Cost} =
\text{Total Distance} +
(\text{Turn Penalty} \times \text{Turn Count})
\]

The algorithm maintains the previous and current node as part of its search state. This allows it to calculate directional changes while exploring possible paths.

The resulting route is displayed using an SVG overlay on the original campus map.

### 3.4 Timetable Management

The timetable module introduces a relational academic scheduling structure.

It separates courses, academic offerings, student enrollment, and individual timetable slots rather than storing an entire timetable as a single record.

**Core entities:**

| Entity | Purpose |
|---|---|
| Course | Stores course details and unique course codes |
| CourseOffering | Represents a course offered for a particular academic year, semester, and section |
| Enrollment | Associates students with course offerings |
| TimetableSlot | Stores the day, time, location, and session type of a scheduled class |

This structure supports multiple offerings of the same course across academic years, semesters, and sections.

### 3.5 Timetable Navigator

The Timetable Navigator extends the manual Student Navigator by automatically determining the starting and destination buildings from a student's timetable.

It reuses the existing campus graph, routing service, and map component.

**Implemented functionality:**

- Retrieve a student's timetable for the relevant weekday.
- Identify the current or most recently completed class.
- Identify the next scheduled class.
- Infer the source and destination buildings.
- Calculate a route between those buildings.
- Display the timetable and highlight the inferred source and destination.
- Display the campus map and turn-by-turn instructions.
- Support live and simulated date/time resolution.

#### Schedule Resolution

The resolver uses the following rules:

| Situation | Source | Destination |
|---|---|---|
| During a class | Current class | Next scheduled class |
| Between classes | Previous completed class | Next upcoming class |
| Before the first class | Not available | First scheduled class |
| After the last class | Last completed class | Not available |
| No scheduled classes | Not available | Not available |

Class intervals use a half-open time range:

\[
\text{Start Time} \leq \text{Current Time} < \text{End Time}
\]

Breaks are inferred from gaps between scheduled classes; separate break records are not required.

#### Live and Simulation Modes

- **Live mode:** Uses the current date and time in the `Asia/Kolkata` timezone.
- **Simulation mode:** Accepts a manually selected date and time, allowing different weekdays and timetable transitions to be demonstrated without waiting for the actual clock.

#### Semester-Aware Access

The student's semester is derived from the admission year and the academic calendar.

| Academic period | Semester type |
|---|---|
| August – January | Odd semester |
| February – July | Even semester |

The current demonstration timetable is restricted to Semester 5 students.

The semester calculation is date-aware, so simulated dates are evaluated against the corresponding academic period.

Section-specific timetable mapping is not part of the current demonstration scope, although the relational schema already supports sections through `CourseOffering`.

---

## 4. Database Design and DBMS Concepts

A major objective of this project is to demonstrate practical database management concepts through an integrated application.

### 4.1 Relational Database Design

MySQL is used for structured entities with well-defined relationships.

The schema separates independent entities into dedicated tables, including:

- Users and roles.
- Students and staff.
- Complaints and complaint lookup tables.
- Complaint assignments.
- Campus locations and navigation graph entities.
- Courses, course offerings, enrollments, and timetable slots.

This avoids storing unrelated information in large, repetitive records.

### 4.2 Entity-Relationship Modelling

The system demonstrates multiple relationship types.

| Relationship | Example |
|---|---|
| One-to-one | User – Student |
| One-to-one | User – Staff |
| Many-to-many | User – Role |
| One-to-many | Student – Complaints |
| One-to-many | Complaint – Assignments |
| Many-to-many through an associative entity | Student – CourseOffering through Enrollment |
| One-to-many | Course – CourseOffering |
| One-to-many | CourseOffering – TimetableSlot |
| One-to-many | CampusLocation – TimetableSlot |
| Many-to-many through an associative entity | CampusLocation – NavigationNode through LocationEntrance |

Associative entities are used where relationships require their own attributes or lifecycle.

For example, `Enrollment` stores the enrollment status, while `ComplaintAssignment` stores assignment timestamps and the identity of the assigning user.

### 4.3 Normalization

The schema applies relational normalization principles by separating independent entities and avoiding unnecessary duplication.

Examples include:

- Separating complaint categories, priorities, and statuses into lookup tables.
- Separating user roles through a junction table.
- Separating courses from course offerings.
- Separating course offerings from individual timetable slots.
- Separating student enrollment from course definitions.
- Maintaining complaint assignment history as separate records.

These design decisions reduce update anomalies and improve data consistency.

### 4.4 Primary Keys and Foreign Keys

Primary keys uniquely identify records across the relational schema.

Foreign keys enforce relationships between dependent entities.

Examples:

- `students.user_id` references `users.user_id`.
- `complaints.created_by_student_id` references `students.student_id`.
- `complaints.category_id` references `complaint_categories.category_id`.
- `course_offerings.course_id` references `courses.course_id`.
- `enrollments.student_id` references `students.student_id`.
- `timetable_slots.offering_id` references `course_offerings.offering_id`.
- `navigation_edges.source_node_id` and `destination_node_id` reference navigation nodes.

Referential integrity is further supported through appropriate deletion rules.

### 4.5 Constraints and Indexing

The schema uses database-level constraints to protect data integrity.

Examples include:

- Unique user email addresses and student USNs.
- Unique course codes.
- Unique student-offering enrollment combinations.
- Unique course offerings for a course, academic year, semester, and section.
- Semester range validation.
- Timetable weekday validation.
- Timetable start-time and end-time validation.
- Unique timetable slot definitions.
- Indexes for frequently queried complaint and timetable attributes.

These constraints complement application-level validation rather than relying on frontend checks alone.

### 4.6 Transaction Management

SQLAlchemy sessions manage relational database transactions.

The application uses transaction operations such as:

- `commit()` to persist successful operations.
- `rollback()` to revert failed operations.
- `flush()` to synchronize pending ORM changes before dependent operations.
- Database constraints to reject invalid records.

The complaint assignment workflow preserves historical records, while the timetable seeder synchronizes existing timetable slots with the declared schedule.

### 4.7 ORM and Object-Relational Mapping

SQLAlchemy maps Python classes to relational database tables.

The application uses:

- Declarative ORM models.
- Typed mapped columns.
- ORM relationships.
- Foreign-key declarations.
- Unique and check constraints.
- SQLAlchemy query expressions.
- Session-based database access.

This allows application services to work with domain entities rather than manually constructing SQL for every operation.

### 4.8 Database Migrations

Alembic manages schema evolution.

Instead of relying on manual table creation, schema changes are represented as versioned migration scripts.

This provides a controlled mechanism for applying database changes as the project evolves.

### 4.9 NoSQL and Polyglot Persistence

The project integrates MySQL and MongoDB for different data requirements.

| Database | Responsibility |
|---|---|
| MySQL | Structured entities and authoritative application state |
| MongoDB | Complaint activity event history |

MongoDB stores event documents containing information such as the complaint ID, event type, actor, timestamp, and event metadata.

This demonstrates **polyglot persistence**: using different database technologies within the same application according to their data requirements.

The two databases do not share a distributed transaction. Complaint creation and updates are committed in MySQL, while MongoDB activity logging is handled separately. Logging failures are recorded without forcing the client to repeat an already successful complaint operation.

---

## 5. Project Structure

```text
smart-campus-management-system/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── dependencies.py
│   │   │   └── security.py
│   │   │
│   │   ├── database/
│   │   │   ├── navigation/
│   │   │   │   ├── navigation_edges.json
│   │   │   │   ├── navigation_nodes_entrances.json
│   │   │   │   ├── navigation_nodes_junctions.json
│   │   │   │   ├── seed_navigation.py
│   │   │   │   └── seed_navigation_edges.py
│   │   │   ├── seed.py
│   │   │   ├── seed_users.py
│   │   │   ├── seed_timetable.py
│   │   │   ├── connections.py
│   │   │   └── session.py
│   │   │
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   │
│   ├── migrations/
│   │   └── versions/
│   │
│   ├── tests/
│   ├── .env.example
│   ├── alembic.ini
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   │   └── maps/
│   │       └── rvce-map.png
│   │
│   └── src/
│       ├── components/
│       ├── context/
│       ├── pages/
│       ├── services/
│       ├── App.jsx
│       └── main.jsx
│
├── docs/
│   ├── db_init.md
│   ├── mongodb-activity-consistency.md
│   └── student-navigator-design.md
│
└── README.md
```

### Backend organization

| Directory | Responsibility |
|---|---|
| `core/` | Authentication, security, and reusable dependencies |
| `database/` | Database connections, sessions, and seed scripts |
| `models/` | SQLAlchemy ORM entities |
| `routers/` | FastAPI endpoints |
| `schemas/` | Pydantic request and response schemas |
| `services/` | Application business logic |
| `migrations/` | Alembic migration history |
| `tests/` | Automated backend test suite |

### Frontend organization

| Directory | Responsibility |
|---|---|
| `components/` | Reusable UI components, including the campus map |
| `context/` | Authentication state |
| `pages/` | Application pages and dashboards |
| `services/` | Backend API communication |

---

## 6. Installation and Setup

### Prerequisites

Install the following before setting up the project:

- Python 3.11 or a compatible version.
- Node.js and npm.
- MySQL Server.
- MongoDB Atlas account or a compatible MongoDB deployment.
- Git.

### 6.1 Clone the Repository

```bash
git clone https://github.com/sponaiyur/smart-campus-management-system.git
cd smart-campus-management-system
```

### 6.2 Backend Setup

Navigate to the backend:

```bash
cd backend
```

Create and activate a virtual environment.

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create the environment configuration:

```powershell
Copy-Item .env.example .env
```

Update `.env` with the appropriate MySQL, MongoDB, JWT, and seed-account credentials.

Example configuration:

```env
# MySQL
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=smart_campus

# MongoDB
MONGODB_URI=your_mongodb_connection_string
MONGODB_DATABASE=smart_campus

# Authentication
JWT_SECRET_KEY=your_long_random_secret
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60

# Seed account passwords
SEED_ADMIN_PASSWORD=your_admin_password
SEED_STUDENT_PASSWORD=your_student_password
SEED_STAFF_PASSWORD=your_staff_password
```

Do not commit `.env` or expose database credentials and JWT secrets.

### 6.3 Database Initialization

Create the MySQL database before running the migrations.

Apply all Alembic migrations:

```bash
alembic upgrade head
```

The migrations create the relational schema.

### 6.4 Seed Initial Data

Run the seed scripts from the `backend/` directory.

Initialize lookup data:

```bash
python -m app.database.seed
```

Create demo users and roles:

```bash
python -m app.database.seed_users
```

Seed campus navigation nodes and entrance mappings:

```bash
python -m app.database.navigation.seed_navigation
```

Seed navigation edges:

```bash
python -m app.database.navigation.seed_navigation_edges
```

Seed the timetable:

```bash
python -m app.database.seed_timetable
```

The timetable seeder requires the demo student and the required campus locations to exist first.

### 6.5 Start the Backend

From the `backend/` directory:

```bash
uvicorn app.main:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

FastAPI interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Health endpoints:

```text
GET /
GET /health
GET /health/databases
```

### 6.6 Frontend Setup

Open another terminal and navigate to the frontend:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Start the Vite development server:

```bash
npm run dev
```

The frontend will be available at:

```text
http://localhost:5173
```

Build the frontend for production:

```bash
npm run build
```

Run linting:

```bash
npm run lint
```

---

## 7. API Overview

The backend exposes REST endpoints through FastAPI.

The following table summarizes the primary API groups.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/login` | Authenticate and obtain a JWT |
| GET | `/auth/me` | Retrieve the authenticated user's details |
| POST | `/auth/register/student` | Register a student |
| POST | `/auth/register/staff` | Register a staff member |
| POST | `/complaints/` | Submit a complaint |
| GET | `/complaints/my` | Retrieve the student's complaints |
| GET | `/complaints/options` | Retrieve complaint form options |
| GET | `/complaints/queue` | Retrieve the staff complaint queue |
| GET | `/complaints/{id}` | Retrieve complaint details |
| POST | `/complaints/{id}/assign` | Assign or reassign a complaint |
| GET | `/complaints/{id}/assignments` | Retrieve assignment history |
| PATCH | `/complaints/{id}/status` | Update complaint status |
| GET | `/complaints/{id}/activity` | Retrieve complaint activity |
| GET | `/navigation/locations` | Retrieve active campus destinations |
| POST | `/navigation/route` | Calculate a route between locations |
| POST | `/timetable/resolve` | Resolve timetable and next campus route |

Protected endpoints require a valid JWT and enforce role-based access on the backend.

For complete request and response schemas, use the interactive Swagger documentation at `/docs`.

---

## 8. Testing

The backend uses Pytest for automated testing.

The test suite covers:

- Authentication and authorization.
- Complaint creation and retrieval.
- Complaint assignment and reassignment.
- Complaint status transitions.
- Complaint activity history.
- Navigation graph construction.
- Turn-aware routing algorithm.
- Navigation service and API behavior.
- Timetable resolution.
- Student semester calculation.

### Run the complete test suite

From the `backend/` directory:

```bash
python -m pytest tests -v
```

Run an individual test module:

```bash
python -m pytest tests/test_timetable_resolver.py -v
```

The project has **69 passing automated test cases** at the current implementation checkpoint.

Navigation and timetable tests use isolated SQLite test fixtures where appropriate, while authentication and complaint tests use the configured MySQL test setup.

Automated tests are complemented by manual end-to-end validation of the frontend, route rendering, and simulated timetable transitions.

---

## 9. Design Decisions and Limitations

The following decisions define the current scope of the implementation.

### Database architecture

- MySQL is the authoritative relational database.
- MongoDB is restricted to complaint activity events.
- Database access is handled exclusively by FastAPI.
- Alembic manages schema changes.

### Authentication

- Passwords are hashed before storage.
- JWTs are used for authenticated API requests.
- Backend role checks enforce authorization independently of frontend route protection.

### Student Navigator

- Starting and destination locations are selected manually in the standalone navigator.
- The campus graph is digitized from the supplied map.
- Graph coordinates are map-relative, not GPS coordinates.
- Edge distances are approximate map-based values, not calibrated walking distances or travel times.
- GPS tracking and automatic live-position rerouting are not implemented.
- Accessibility-aware routing, stairs, and ramps are not explicitly modelled.

### Timetable Navigator

- The timetable uses recurring weekday slots.
- The source location is inferred from the current or most recently completed class.
- The destination is the next scheduled class.
- Live and simulated resolution use the `Asia/Kolkata` timezone.
- The current demonstration timetable is restricted to Semester 5 students.
- Semester calculation follows the August–January and February–July academic split.
- Section-specific timetable mapping is deferred, although the database model supports course-offering sections.
- Building assignments in the demonstration timetable are representative mappings used to demonstrate route generation; they are not intended to assert actual classroom locations.

### NoSQL consistency

MySQL and MongoDB do not participate in a distributed transaction. Complaint activity logging is handled separately from the authoritative relational transaction. A failure to write an activity event does not cause the already committed complaint operation to be repeated.

---

## 10. Future Enhancements

Potential extensions beyond the current implementation include:

- Section-specific timetable assignment and enrollment.
- Administrative timetable management.
- Expanded academic scheduling and semester progression.
- GPS or QR-assisted starting-location identification.
- Accessibility-aware route generation.
- Calibrated physical walking distances.
- Campus path closures and graph updates.
- More advanced complaint analytics and reporting.
- Expanded audit and operational monitoring.

These are possible future improvements and are not prerequisites for the current implementation.

---

## 11. Learning Outcomes and DBMS Concepts Demonstrated

The project demonstrates how database concepts translate into a working full-stack application.

| DBMS Concept | Implementation |
|---|---|
| Relational data modelling | Structured MySQL entities |
| ER modelling | Users, roles, students, complaints, courses, and navigation entities |
| One-to-one relationships | User–Student and User–Staff |
| One-to-many relationships | Student–Complaint and CourseOffering–TimetableSlot |
| Many-to-many relationships | User–Role and Student–CourseOffering |
| Associative entities | Enrollment, LocationEntrance, and UserRole |
| Normalization | Separation of lookup data, independent entities, and relationship records |
| Primary keys | Unique entity identification |
| Foreign keys | Referential integrity |
| Unique constraints | Prevention of duplicate registrations and enrollments |
| Check constraints | Semester, weekday, and timetable validation |
| Indexing | Optimized lookup and filtering of frequently queried records |
| Transactions | Commit, rollback, and flush operations |
| ORM | SQLAlchemy declarative models and relationships |
| Database migrations | Alembic version-controlled schema evolution |
| Relational and NoSQL integration | MySQL with MongoDB Atlas |
| Event-oriented data storage | Complaint activity events |
| Query processing | Joins and filtered SQLAlchemy queries |
| Data integrity | Database constraints and application-level validation |

Beyond database implementation, the project also integrates backend API design, authentication, frontend state management, graph algorithms, and automated testing.

---

## 12. Conclusion

The Smart Campus Management System brings together multiple campus workflows under a unified application.

Its implementation demonstrates the practical application of relational database design, normalization, entity relationships, constraints, transaction management, ORM-based development, schema migrations, and integration with a NoSQL database.

The Student Navigator and Timetable Navigator extend the project beyond conventional CRUD operations by combining structured campus data with graph-based route calculation and time-aware scheduling logic.

The result is a modular, database-driven campus application that demonstrates how DBMS concepts can support practical, interconnected software systems.

**Repository:** https://github.com/sponaiyur/smart-campus-management-system