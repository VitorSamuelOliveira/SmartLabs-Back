# Monitoring API

Django REST Framework API for managing locations, microcontrollers, sensors and
sensor readings. It provides JWT authentication, role-based permissions, an
audit trail of every change and interactive OpenAPI documentation.

## Requirements

- Python 3.10 or newer
- MySQL 8 (or SQLite for a quick local run, see [Using SQLite](#using-sqlite))
- On Linux, the build tools needed by `mysqlclient`:
  `sudo apt install build-essential pkg-config default-libmysqlclient-dev`

## Quick start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install the dependencies
pip install -r requirements.txt

# 3. Configure the environment
cp .env.example .env             # Windows: copy .env.example .env
# edit .env and set the database credentials

# 4. Create the database (MySQL)
mysql -u root -p -e "CREATE DATABASE monitoring CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 5. Apply the migrations
python manage.py migrate

# 6. Create the demo users
python manage.py create_demo_users

# 7. (Optional) load the sample data
python manage.py import_csv

# 8. Start the server
python manage.py runserver
```

The API is now available at `http://localhost:8000/api/`.

| URL | What it is |
|---|---|
| `/api/docs/` | Swagger UI (interactive) |
| `/api/redoc/` | ReDoc |
| `/api/schema/` | Raw OpenAPI schema |
| `/admin/` | Django admin (superusers only) |

## Configuration

Settings are read from environment variables, or from a `.env` file in the
project root.

| Variable | Default | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | insecure dev key | **Set a unique value outside local development.** |
| `DJANGO_DEBUG` | `1` | Use `0` in production. |
| `DJANGO_ALLOWED_HOSTS` | empty | Comma-separated host names, required when `DJANGO_DEBUG=0`. |
| `DB_ENGINE` | `mysql` | `mysql` or `sqlite3`. |
| `DB_NAME` | `monitoring` | Database name. |
| `DB_USER` | `root` | Database user. |
| `DB_PASSWORD` | `root` | Database password. |
| `DB_HOST` | `127.0.0.1` | Database host. |
| `DB_PORT` | `3306` | Database port. |

### Using SQLite

To run without a MySQL server, set `DB_ENGINE=sqlite3` in `.env` (or in the
shell). The database is created as `db.sqlite3` in the project root, so step 4
can be skipped.

## Demo users

`python manage.py create_demo_users` creates or resets these accounts. They are
meant for local development only.

| Username | Password | Role |
|---|---|---|
| `lin` | `123` | Administrator (superuser) |
| `senai.admin` | `senai123` | Administrator (superuser) |
| `senai` | `senai123` | Regular user (read-only) |

## Using the API

### 1. Get a token

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "senai.admin", "password": "senai123"}'
```

The response contains an `access` token (valid for 25 minutes) and a `refresh`
token (valid for 12 hours). Renew the access token at `/api/auth/refresh/`.

### 2. Call an endpoint

```bash
TOKEN="<paste the access token>"

# Read (any authenticated user)
curl http://localhost:8000/api/locations/ -H "Authorization: Bearer $TOKEN"

# Write (administrators only)
curl -X POST http://localhost:8000/api/locations/ \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Lab 1", "description": "Block A"}'
```

In Swagger UI, click **Authorize** and paste the `access` token; the `Bearer`
prefix is added for you.

### Permissions

- Any authenticated user can read (GET).
- Creating, updating and deleting requires the `ADMIN` role or a superuser.
- DELETE on records with an `is_active` flag deactivates them instead of
  removing them. Catalogue entries still used by other records return `409`.
- `/api/users/` accepts `multipart/form-data`, not JSON, because of the profile
  photo upload.

### Endpoints

| Resource | Route |
|---|---|
| Login / refresh / verify | `/api/auth/login/`, `/api/auth/refresh/`, `/api/auth/verify/` |
| Users | `/api/users/` |
| Locations | `/api/locations/` |
| Equipment models | `/api/equipment-models/` |
| Microcontrollers | `/api/microcontrollers/` |
| Sensor models | `/api/sensor-models/` |
| Sensors | `/api/sensors/` and `/api/sensors/<id>/summary/` |
| Readings | `/api/readings/` |
| Maintenance records | `/api/maintenance-records/` |
| Audit log | `/api/audit-logs/` |

All list endpoints accept `?ordering=field,-other_field`. Microcontrollers and
sensors also accept `?is_active=true|false`. Readings and maintenance records
accept `sensor`, `location`, `date_from` and `date_to` (`YYYY-MM-DD`);
maintenance records also accept `technician`. The full list of parameters is in
Swagger UI.

## Sample data

There are two independent datasets. Use **one** of them on a fresh database,
not both.

### CSV (`data/csv/`)

Small dataset: 3 users, 6 locations, 5 microcontrollers and 20 sensors. Rows are
validated by the API serializers, and rows that already exist are skipped, so
the command is safe to repeat.

```bash
python manage.py import_csv
python manage.py import_csv --directory path/to/csv
```

The import runs in a single transaction and is rolled back if any row is
invalid. `readings.csv` is optional. All users in `users.csv` have the password
`senha12345`.

### SQL (`data/sql/`)

Larger dataset: 5 users, 8 locations, 12 microcontrollers, 31 sensors and 1,248
readings. Run it on an empty, already-migrated MySQL database, in this order:

```bash
mysql -u root -p monitoring < data/sql/01_registry.sql
mysql -u root -p monitoring < data/sql/02_readings.sql
```

All users in the script have the password `senha12345`.

## Tests

```bash
DB_ENGINE=sqlite3 python manage.py test        # Windows (PowerShell): $env:DB_ENGINE="sqlite3"; python manage.py test
```

With MySQL, plain `python manage.py test` works too; the database user needs
permission to create a `test_monitoring` database.

## Project layout

```
config/                 Django settings and root URLs
monitoring/
  models.py             Database models
  serializers.py        Validation and representation
  views.py              Viewsets and endpoints
  permissions.py        Role-based access rules
  audit.py              Audit trail recorder and viewset mixin
  query_params.py       Query-string filters
  ordering.py           ?ordering= support
  openapi.py            Swagger documentation helpers
  management/commands/  create_demo_users, import_csv
  tests/                Test suite
data/csv/               Sample data (loaded by import_csv)
data/sql/               Sample data (MySQL scripts)
media/users/            Uploaded profile photos
```

## Troubleshooting

- **`mysqlclient` fails to install:** install the build tools listed under
  [Requirements](#requirements), or use SQLite for local work.
- **`Access denied for user` or `Unknown database`:** check the `DB_*` values in
  `.env` and make sure the database from step 4 exists.
- **`DisallowedHost`:** with `DJANGO_DEBUG=0`, list your host names in
  `DJANGO_ALLOWED_HOSTS`.
- **`401` on every request:** the access token expired after 25 minutes; log in
  again or use `/api/auth/refresh/`.
- **`403` when creating or editing:** the account does not have the `ADMIN`
  role.
