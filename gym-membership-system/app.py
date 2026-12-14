"""CherryPy application for the GymFlow membership management system."""

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlencode

import cherrypy
import pymysql
from jinja2 import Environment, FileSystemLoader, select_autoescape

from database import database_cursor


PROJECT_DIR = Path(__file__).resolve().parent
TEMPLATE_ENV = Environment(
    loader=FileSystemLoader(PROJECT_DIR / "templates"),
    autoescape=select_autoescape(("html", "xml")),
)
TEMPLATE_ENV.filters["currency"] = lambda value: f"${Decimal(value):,.2f}"


def fetch_all(sql, values=()):
    with database_cursor() as cursor:
        cursor.execute(sql, values)
        return cursor.fetchall()


def fetch_one(sql, values=()):
    with database_cursor() as cursor:
        cursor.execute(sql, values)
        return cursor.fetchone()


def _render(template_name, **context):
    template = TEMPLATE_ENV.get_template(template_name)
    context.setdefault("current_date", date.today().isoformat())
    return template.render(**context)


def _redirect(path, message):
    raise cherrypy.HTTPRedirect(f"{path}?{urlencode({'message': message})}")


def _date(value, label):
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError) as error:
        raise cherrypy.HTTPError(400, f"Enter a valid {label} date.") from error


def _positive_int(value, label):
    try:
        result = int(value)
    except (TypeError, ValueError) as error:
        raise cherrypy.HTTPError(400, f"{label} must be a whole number.") from error
    if result <= 0:
        raise cherrypy.HTTPError(400, f"{label} must be greater than zero.")
    return result


def _money(value, label="Amount"):
    try:
        result = Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as error:
        raise cherrypy.HTTPError(400, f"{label} must be a valid number.") from error
    if not result.is_finite() or result < 0 or result > Decimal("999999.99"):
        raise cherrypy.HTTPError(400, f"{label} must be between 0 and 999999.99.")
    return result.quantize(Decimal("0.01"))


def _choice(value, choices, label):
    if value not in choices:
        raise cherrypy.HTTPError(400, f"Choose a valid {label}.")
    return value


def _perform_write(path, success_message, operation):
    try:
        operation()
    except ValueError as error:
        _redirect(path, str(error))
    except pymysql.err.IntegrityError as error:
        if error.args and error.args[0] == 1062:
            _redirect(path, "That record already exists. Check for a duplicate email or name.")
        if error.args and error.args[0] in (1451, 1452):
            _redirect(path, "This record is linked to other records and cannot be changed or deleted.")
        raise
    _redirect(path, success_message)


class GymFlow:
    @cherrypy.expose
    def index(self, message=""):
        return self.dashboard(message)

    @cherrypy.expose
    def dashboard(self, message=""):
        totals = fetch_one(
            """
            SELECT
                (SELECT COUNT(*) FROM Members) AS members,
                (SELECT COUNT(*) FROM Memberships
                 WHERE status = 'active'
                   AND start_date <= CURRENT_DATE
                   AND end_date >= CURRENT_DATE) AS active_memberships,
                (SELECT COUNT(*) FROM Memberships
                 WHERE status = 'expired' OR end_date < CURRENT_DATE) AS expired_memberships,
                (SELECT COALESCE(SUM(amount), 0) FROM Payments
                 WHERE payment_status = 'paid') AS revenue
            """
        )
        membership_chart = fetch_all(
            """
            SELECT status AS label, COUNT(*) AS value
            FROM Memberships
            GROUP BY status
            ORDER BY status
            """
        )
        revenue_chart = fetch_all(
            """
            SELECT DATE_FORMAT(payment_date, '%%b %%Y') AS label,
                   SUM(amount) AS value
            FROM Payments
            WHERE payment_status = 'paid'
              AND payment_date >= DATE_SUB(CURRENT_DATE, INTERVAL 5 MONTH)
            GROUP BY YEAR(payment_date), MONTH(payment_date), DATE_FORMAT(payment_date, '%%b %%Y')
            ORDER BY YEAR(payment_date), MONTH(payment_date)
            """
        )
        for chart in (membership_chart, revenue_chart):
            largest = max((float(row["value"]) for row in chart), default=0)
            for row in chart:
                row["width"] = round(float(row["value"]) / largest * 100) if largest else 0
        return _render(
            "dashboard.html",
            title="Dashboard",
            message=message,
            totals=totals,
            membership_chart=membership_chart,
            revenue_chart=revenue_chart,
        )

    @cherrypy.expose
    def members(self, q="", edit="", message=""):
        search = f"%{q.strip()}%"
        records = fetch_all(
            """
            SELECT member_id, first_name, last_name, email, phone, date_joined, date_of_birth
            FROM Members
            WHERE first_name LIKE %s OR last_name LIKE %s OR email LIKE %s OR phone LIKE %s
            ORDER BY last_name, first_name
            """,
            (search, search, search, search),
        )
        member = fetch_one(
            "SELECT * FROM Members WHERE member_id = %s",
            (edit,),
        ) if edit else None
        return _render(
            "members.html",
            title="Members",
            message=message,
            members=records,
            member=member,
            query=q,
        )

    @cherrypy.expose
    def save_member(
        self, member_id="", first_name="", last_name="", email="", phone="",
        date_joined="", date_of_birth="",
    ):
        first_name, last_name = first_name.strip(), last_name.strip()
        email, phone = email.strip(), phone.strip()
        if not all((first_name, last_name, email, phone, date_of_birth)):
            _redirect("/members", "Complete all required member fields.")
        if "@" not in email or " " in email:
            _redirect("/members", "Enter a valid email address.")
        joined = _date(date_joined, "join") if date_joined else date.today().isoformat()
        birth = _date(date_of_birth, "date of birth")

        def save():
            with database_cursor(commit=True) as cursor:
                if member_id:
                    cursor.execute(
                        """
                        UPDATE Members
                        SET first_name=%s, last_name=%s, email=%s, phone=%s,
                            date_joined=%s, date_of_birth=%s
                        WHERE member_id=%s
                        """,
                        (first_name, last_name, email, phone, joined, birth,
                         _positive_int(member_id, "Member ID")),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO Members
                            (first_name, last_name, email, phone, date_joined, date_of_birth)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (first_name, last_name, email, phone, joined, birth),
                    )

        _perform_write("/members", "Member saved.", save)

    @cherrypy.expose
    def delete_member(self, member_id=""):
        member_id = _positive_int(member_id, "Member ID")

        def delete():
            with database_cursor(commit=True) as cursor:
                cursor.execute("DELETE FROM Members WHERE member_id=%s", (member_id,))

        _perform_write("/members", "Member deleted.", delete)

    @cherrypy.expose
    def memberships(self, edit="", edit_plan="", message=""):
        plans = fetch_all("SELECT * FROM Membership_Plans ORDER BY plan_name")
        records = fetch_all(
            """
            SELECT ms.membership_id, ms.member_id, ms.plan_id, ms.start_date,
                   ms.end_date, ms.status, m.first_name, m.last_name, p.plan_name
            FROM Memberships AS ms
            JOIN Members AS m ON m.member_id = ms.member_id
            JOIN Membership_Plans AS p ON p.plan_id = ms.plan_id
            ORDER BY ms.start_date DESC, ms.membership_id DESC
            """
        )
        members = fetch_all(
            "SELECT member_id, first_name, last_name FROM Members ORDER BY last_name, first_name"
        )
        membership = fetch_one(
            "SELECT * FROM Memberships WHERE membership_id=%s", (edit,)
        ) if edit else None
        plan = fetch_one(
            "SELECT * FROM Membership_Plans WHERE plan_id=%s", (edit_plan,)
        ) if edit_plan else None
        return _render(
            "memberships.html",
            title="Memberships & Plans",
            message=message,
            plans=plans,
            memberships=records,
            members=members,
            membership=membership,
            plan=plan,
        )

    @cherrypy.expose
    def save_plan(self, plan_id="", plan_name="", duration_months="", price="", description=""):
        plan_name, description = plan_name.strip(), description.strip()
        if not plan_name or not description:
            _redirect("/memberships", "Enter a plan name and description.")
        duration = _positive_int(duration_months, "Duration")
        amount = _money(price, "Price")

        def save():
            with database_cursor(commit=True) as cursor:
                if plan_id:
                    cursor.execute(
                        """
                        UPDATE Membership_Plans
                        SET plan_name=%s, duration_months=%s, price=%s, description=%s
                        WHERE plan_id=%s
                        """,
                        (plan_name, duration, amount, description,
                         _positive_int(plan_id, "Plan ID")),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO Membership_Plans
                            (plan_name, duration_months, price, description)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (plan_name, duration, amount, description),
                    )

        _perform_write("/memberships", "Membership plan saved.", save)

    @cherrypy.expose
    def delete_plan(self, plan_id=""):
        plan_id = _positive_int(plan_id, "Plan ID")

        def delete():
            with database_cursor(commit=True) as cursor:
                cursor.execute("DELETE FROM Membership_Plans WHERE plan_id=%s", (plan_id,))

        _perform_write("/memberships", "Plan deleted.", delete)

    @cherrypy.expose
    def save_membership(
        self, membership_id="", member_id="", plan_id="", start_date="", end_date="", status="active"
    ):
        member_id = _positive_int(member_id, "Member")
        plan_id = _positive_int(plan_id, "Plan")
        start = _date(start_date, "start")
        end = _date(end_date, "end")
        if end < start:
            _redirect("/memberships", "The end date must be on or after the start date.")
        status = _choice(status, ("active", "expired", "cancelled"), "membership status")

        def save():
            with database_cursor(commit=True) as cursor:
                if membership_id:
                    cursor.execute(
                        """
                        UPDATE Memberships
                        SET member_id=%s, plan_id=%s, start_date=%s, end_date=%s, status=%s
                        WHERE membership_id=%s
                        """,
                        (member_id, plan_id, start, end, status,
                         _positive_int(membership_id, "Membership ID")),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO Memberships
                            (member_id, plan_id, start_date, end_date, status)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (member_id, plan_id, start, end, status),
                    )

        _perform_write("/memberships", "Membership assignment saved.", save)

    @cherrypy.expose
    def delete_membership(self, membership_id=""):
        membership_id = _positive_int(membership_id, "Membership ID")

        def delete():
            with database_cursor(commit=True) as cursor:
                cursor.execute(
                    "DELETE FROM Memberships WHERE membership_id=%s", (membership_id,)
                )

        _perform_write("/memberships", "Membership deleted.", delete)

    @cherrypy.expose
    def payments(self, message=""):
        records = fetch_all(
            """
            SELECT py.payment_id, py.payment_date, py.amount, py.payment_method,
                   py.payment_status, py.membership_id, m.first_name, m.last_name,
                   p.plan_name
            FROM Payments AS py
            JOIN Memberships AS ms ON ms.membership_id=py.membership_id
            JOIN Members AS m ON m.member_id=ms.member_id
            JOIN Membership_Plans AS p ON p.plan_id=ms.plan_id
            ORDER BY py.payment_date DESC, py.payment_id DESC
            """
        )
        memberships = fetch_all(
            """
            SELECT ms.membership_id, m.first_name, m.last_name, p.plan_name
            FROM Memberships AS ms
            JOIN Members AS m ON m.member_id=ms.member_id
            JOIN Membership_Plans AS p ON p.plan_id=ms.plan_id
            ORDER BY m.last_name, m.first_name
            """
        )
        return _render(
            "payments.html",
            title="Payments",
            message=message,
            payments=records,
            memberships=memberships,
        )

    @cherrypy.expose
    def save_payment(
        self, membership_id="", payment_date="", amount="", payment_method="", payment_status="pending"
    ):
        membership_id = _positive_int(membership_id, "Membership")
        paid_on = _date(payment_date, "payment")
        amount = _money(amount)
        payment_method = _choice(
            payment_method, ("cash", "card", "bank_transfer"), "payment method"
        )
        payment_status = _choice(
            payment_status, ("pending", "paid", "failed", "refunded"), "payment status"
        )

        def save():
            with database_cursor(commit=True) as cursor:
                cursor.execute(
                    """
                    INSERT INTO Payments
                        (membership_id, payment_date, amount, payment_method, payment_status)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (membership_id, paid_on, amount, payment_method, payment_status),
                )

        _perform_write("/payments", "Payment recorded.", save)

    @cherrypy.expose
    def trainers(self, edit="", message=""):
        trainers = fetch_all("SELECT * FROM Trainers ORDER BY last_name, first_name")
        trainer = fetch_one("SELECT * FROM Trainers WHERE trainer_id=%s", (edit,)) if edit else None
        return _render(
            "trainers.html",
            title="Trainers",
            message=message,
            trainers=trainers,
            trainer=trainer,
        )

    @cherrypy.expose
    def save_trainer(self, trainer_id="", first_name="", last_name="", email="", specialty=""):
        first_name, last_name = first_name.strip(), last_name.strip()
        email, specialty = email.strip(), specialty.strip()
        if not all((first_name, last_name, email, specialty)):
            _redirect("/trainers", "Complete all trainer fields.")
        if "@" not in email or " " in email:
            _redirect("/trainers", "Enter a valid email address.")

        def save():
            with database_cursor(commit=True) as cursor:
                if trainer_id:
                    cursor.execute(
                        """
                        UPDATE Trainers SET first_name=%s, last_name=%s, email=%s, specialty=%s
                        WHERE trainer_id=%s
                        """,
                        (first_name, last_name, email, specialty,
                         _positive_int(trainer_id, "Trainer ID")),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO Trainers (first_name, last_name, email, specialty)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (first_name, last_name, email, specialty),
                    )

        _perform_write("/trainers", "Trainer saved.", save)

    @cherrypy.expose
    def delete_trainer(self, trainer_id=""):
        trainer_id = _positive_int(trainer_id, "Trainer ID")

        def delete():
            with database_cursor(commit=True) as cursor:
                cursor.execute("DELETE FROM Trainers WHERE trainer_id=%s", (trainer_id,))

        _perform_write("/trainers", "Trainer deleted.", delete)

    @cherrypy.expose
    def classes(self, q="", edit="", message=""):
        search = f"%{q.strip()}%"
        records = fetch_all(
            """
            SELECT c.*, t.first_name AS trainer_first, t.last_name AS trainer_last
            FROM Classes AS c
            JOIN Trainers AS t ON t.trainer_id=c.trainer_id
            WHERE c.class_name LIKE %s OR c.location LIKE %s
                 OR t.first_name LIKE %s OR t.last_name LIKE %s
            ORDER BY c.class_date, c.class_time
            """,
            (search, search, search, search),
        )
        trainers = fetch_all(
            "SELECT trainer_id, first_name, last_name FROM Trainers ORDER BY last_name, first_name"
        )
        members = fetch_all(
            "SELECT member_id, first_name, last_name FROM Members ORDER BY last_name, first_name"
        )
        class_record = fetch_one("SELECT * FROM Classes WHERE class_id=%s", (edit,)) if edit else None
        registrations = fetch_all(
            """
            SELECT cr.registration_id, cr.member_id, cr.class_id, cr.registration_date,
                   cr.attendance_status, m.first_name, m.last_name, c.class_name, c.class_date
            FROM Class_Registrations AS cr
            JOIN Members AS m ON m.member_id=cr.member_id
            JOIN Classes AS c ON c.class_id=cr.class_id
            ORDER BY c.class_date DESC, c.class_name, m.last_name
            """
        )
        return _render(
            "classes.html",
            title="Fitness Classes",
            message=message,
            classes=records,
            trainers=trainers,
            members=members,
            class_record=class_record,
            registrations=registrations,
            query=q,
        )

    @cherrypy.expose
    def save_class(
        self, class_id="", trainer_id="", class_name="", class_date="", class_time="",
        capacity="", location="",
    ):
        class_name, location = class_name.strip(), location.strip()
        if not class_name or not location or not class_time:
            _redirect("/classes", "Complete all class fields.")
        trainer_id = _positive_int(trainer_id, "Trainer")
        class_date = _date(class_date, "class")
        capacity = _positive_int(capacity, "Capacity")

        def save():
            with database_cursor(commit=True) as cursor:
                if class_id:
                    cursor.execute(
                        """
                        UPDATE Classes
                        SET trainer_id=%s, class_name=%s, class_date=%s, class_time=%s,
                            capacity=%s, location=%s
                        WHERE class_id=%s
                        """,
                        (trainer_id, class_name, class_date, class_time, capacity, location,
                         _positive_int(class_id, "Class ID")),
                    )
                else:
                    cursor.execute(
                        """
                        INSERT INTO Classes
                            (trainer_id, class_name, class_date, class_time, capacity, location)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        """,
                        (trainer_id, class_name, class_date, class_time, capacity, location),
                    )

        _perform_write("/classes", "Class saved.", save)

    @cherrypy.expose
    def delete_class(self, class_id=""):
        class_id = _positive_int(class_id, "Class ID")

        def delete():
            with database_cursor(commit=True) as cursor:
                cursor.execute("DELETE FROM Classes WHERE class_id=%s", (class_id,))

        _perform_write("/classes", "Class deleted.", delete)

    @cherrypy.expose
    def register_member(self, class_id="", member_id=""):
        class_id = _positive_int(class_id, "Class")
        member_id = _positive_int(member_id, "Member")

        def register():
            with database_cursor(commit=True) as cursor:
                cursor.execute(
                    "SELECT capacity FROM Classes WHERE class_id=%s", (class_id,)
                )
                class_record = cursor.fetchone()
                if not class_record:
                    raise ValueError("Choose an existing class.")
                cursor.execute(
                    """
                    SELECT COUNT(*) AS registered FROM Class_Registrations
                    WHERE class_id=%s AND attendance_status <> 'cancelled'
                    """,
                    (class_id,),
                )
                if cursor.fetchone()["registered"] >= class_record["capacity"]:
                    raise ValueError("This class has reached its registration capacity.")
                cursor.execute(
                    """
                    INSERT INTO Class_Registrations (member_id, class_id)
                    VALUES (%s, %s)
                    """,
                    (member_id, class_id),
                )

        _perform_write("/classes", "Member registered for the class.", register)

    @cherrypy.expose
    def update_attendance(self, registration_id="", attendance_status=""):
        registration_id = _positive_int(registration_id, "Registration ID")
        attendance_status = _choice(
            attendance_status, ("registered", "attended", "absent", "cancelled"),
            "attendance status",
        )

        def update():
            with database_cursor(commit=True) as cursor:
                cursor.execute(
                    """
                    UPDATE Class_Registrations SET attendance_status=%s
                    WHERE registration_id=%s
                    """,
                    (attendance_status, registration_id),
                )

        _perform_write("/classes", "Attendance updated.", update)

    @cherrypy.expose
    def reports(self, message=""):
        membership_stats = fetch_all(
            """
            SELECT status, COUNT(*) AS total
            FROM Memberships
            GROUP BY status
            ORDER BY status
            """
        )
        payment_revenue = fetch_all(
            """
            SELECT DATE_FORMAT(payment_date, '%%b %%Y') AS month,
                   SUM(amount) AS revenue, COUNT(*) AS payment_count
            FROM Payments
            WHERE payment_status='paid'
            GROUP BY YEAR(payment_date), MONTH(payment_date), DATE_FORMAT(payment_date, '%%b %%Y')
            ORDER BY YEAR(payment_date) DESC, MONTH(payment_date) DESC
            LIMIT 12
            """
        )
        class_stats = fetch_all(
            """
            SELECT c.class_name, c.class_date, COUNT(cr.registration_id) AS registrations,
                   SUM(cr.attendance_status='attended') AS attended
            FROM Classes AS c
            LEFT JOIN Class_Registrations AS cr ON cr.class_id=c.class_id
            GROUP BY c.class_id, c.class_name, c.class_date
            ORDER BY c.class_date DESC, c.class_name
            """
        )
        return _render(
            "reports.html",
            title="Reports",
            message=message,
            membership_stats=membership_stats,
            payment_revenue=payment_revenue,
            class_stats=class_stats,
        )


if __name__ == "__main__":
    cherrypy.quickstart(
        GymFlow(),
        "/",
        {
            "global": {
                "server.socket_host": "127.0.0.1",
                "server.socket_port": 8080,
            },
            "/static": {
                "tools.staticdir.on": True,
                "tools.staticdir.dir": str(PROJECT_DIR / "static"),
            },
        },
    )
