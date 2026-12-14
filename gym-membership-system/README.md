# GymFlow

GymFlow is a small browser-based gym management project built with Python,
CherryPy, MySQL, and PyMySQL.

## Project files

```text
gym-membership-system/
├── app.py                  # CherryPy routes, database actions, and page data
├── database.py             # MySQL connection settings
├── requirements.txt         # Python packages
├── database/
│   └── gymflow.sql          # Seven-table schema and demonstration records
├── templates/               # Jinja2 HTML pages
└── static/
    └── style.css            # Shared site styling
```

## Run locally

Use MySQL 8.0.16 or newer so `CHECK` constraints are enforced. The SQL file
creates the `gymflow` database, all seven tables, and demonstration records.
Import it from this directory:

```bash
mysql -u root -p < database/gymflow.sql
```

You can confirm the import in the MySQL client:

```sql
USE gymflow;
SHOW TABLES;
SELECT COUNT(*) FROM Members;
```

Create and activate a Python virtual environment, then install the packages:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, activate it with:

```powershell
.\.venv\Scripts\Activate.ps1
```

Set the connection settings in the same terminal. Use a MySQL account that can
read and write the `gymflow` database; do not put its password in a source file.

Linux/macOS:

```bash
export GYMFLOW_DB_HOST=localhost
export GYMFLOW_DB_PORT=3306
export GYMFLOW_DB_USER=gymflow_user
export GYMFLOW_DB_PASSWORD='your-local-password'
```

Windows PowerShell:

```powershell
$env:GYMFLOW_DB_HOST = "localhost"
$env:GYMFLOW_DB_PORT = "3306"
$env:GYMFLOW_DB_USER = "gymflow_user"
$env:GYMFLOW_DB_PASSWORD = "your-local-password"
```

Start the website:

```bash
python app.py
```

Open <http://127.0.0.1:8080>. Stop the development server with `Ctrl+C`.

## Common setup errors

- **Can't connect to MySQL:** Start the MySQL server and check the host and port.
- **Access denied:** Check the username/password variables and that this account
  has privileges on `gymflow`.
- **Unknown database or missing tables:** Import `database/gymflow.sql` again
  using the same MySQL server configured in the environment variables.
- **Address already in use:** Stop the other process using port `8080`, or
  change `server.socket_port` in `app.py`.

## Two-person collaboration

Both people should clone the same GitHub repository, install the dependencies,
and import the shared SQL file into their own local MySQL instance. Keep schema
changes in `database/gymflow.sql` and coordinate them before merging.

- **Person 1:** Members, membership plans and assignments, and payments.
- **Person 2:** Trainers, classes, registrations, and attendance.
- **Together:** Schema, dashboard, reports, visual styling, and testing.

The database connection uses environment variables so each computer can keep
its own local MySQL credentials. `.env`, virtual environments, and Python cache
files are excluded from Git.
