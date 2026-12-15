# GymFlow — Partner 2
Standalone local classroom demo. Requires Python 3, MySQL 8.0.16+ and a MySQL account with SELECT, INSERT, UPDATE, DELETE privileges on the demo database.

## Setup inside Ubuntu
Run from this folder:

    sudo mysql < demo_members.sql
    sudo mysql gymflow_demo < classes.sql

Create a local application account in `sudo mysql` (replace the example password):

    CREATE USER 'gymflow'@'localhost' IDENTIFIED BY 'replace-with-your-own-password';
    GRANT SELECT, INSERT, UPDATE, DELETE ON gymflow_demo.* TO 'gymflow'@'localhost';
    EXIT;

Then in the terminal:

    sudo apt install python3-venv
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    read -rsp 'MySQL password: ' DB_PASSWORD; echo
    export DB_PASSWORD
    python classes_app.py

Open http://localhost:8080 inside Ubuntu. Add a trainer, then a future class, then register Alex or Jordan. Set capacity to 1 and try a second registration. For attendance testing create a class in the near future, register, then wait until it starts. Ctrl+C stops the server.

## Integration
Do not import demo_members.sql into the shared database. Partner 1 must create Members(member_id INT primary key, first_name, last_name) first; confirm exact case and signedness. Import classes.sql into the shared database, set DB_NAME to its name, and grant the app account appropriate privileges. Import ClassesApp in the shared CherryPy app and mount it at /fitness/ (or attach it as a child controller). The links are relative. Coordinate port, credentials and styling. This demo has no authentication, CSRF protection, membership eligibility checks or trainer schedule collision checks; do not expose it publicly. Class deletion preserves registration history by rejecting deletes with dependent records.

Python syntax checked only; MySQL/browser integration has not been run here.
