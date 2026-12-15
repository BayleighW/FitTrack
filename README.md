# GymFlow

GymFlow is a local classroom gym-management application built with Python, CherryPy, MySQL, PyMySQL, and Jinja2.

## What is included in this branch

- Member management: add, search, edit, view, and delete members.
- Membership plans: create and view plans.
- Membership assignments: assign a plan to a member and calculate the end date from the plan duration.
- Payments: record cash, card, or other payments with Paid, Pending, or Failed status.
- Revenue: calculate the total of payments marked Paid.

This branch runs the member, membership, and payment section on its own. It does not require the partner's classes application.

## Requirements

- Python 3
- MySQL 8.0.16 or newer

Install the Python packages:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Create the database

From the repository root, create the database:

```bash
sudo mysql -e "CREATE DATABASE IF NOT EXISTS gymflow_demo;"
```

Import the SQL files in this order:

```bash
sudo mysql gymflow_demo < Database/Members.sql
sudo mysql gymflow_demo < Database/Membership.sql
sudo mysql gymflow_demo < Database/Payments.sql
```

Create a local MySQL account (choose your own password):

```sql
CREATE USER 'gymflow'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON gymflow_demo.* TO 'gymflow'@'localhost';
FLUSH PRIVILEGES;
```

If the `gymflow` account already exists, use `ALTER USER` to change its password instead of running `CREATE USER` again.

## Start GymFlow

Activate the virtual environment if it is not already active, then set the database password and start the application:

```bash
export DB_HOST=localhost
export DB_USER=gymflow
export DB_NAME=gymflow_demo
export DB_PASSWORD='your-mysql-password'
python members_app.py
```

Open **http://localhost:8080** in your browser. The Members, Memberships, and Payments pages are available from the top navigation.

Press `Ctrl+C` in the terminal to stop the server.

## Important notes

- This is a local classroom demo. Do not expose it to the public internet.
- The application records payment information for demonstration only. It does not process real card payments.
- A member with existing membership or class-registration records cannot be deleted because those records reference the member.
- Keep your MySQL password private. Do not commit it to GitHub.

## Branch

Work is on the `person1-members` branch. Review and test it before merging it into `main`.