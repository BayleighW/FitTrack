import os
import calendar
from datetime import date
from decimal import Decimal, InvalidOperation

import cherrypy
import pymysql
from jinja2 import Environment, FileSystemLoader, select_autoescape


class BaseController:
    def __init__(self, template_dir='Templates'):
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html'])
        )

    def db(self):
        password = os.environ.get('DB_PASSWORD')
        if not password:
            raise RuntimeError('Set the DB_PASSWORD environment variable before starting GymFlow.')
        return pymysql.connect(
            host=os.getenv('DB_HOST', 'localhost'),
            user=os.getenv('DB_USER', 'gymflow'),
            password=password,
            database=os.getenv('DB_NAME', 'gymflow_demo'),
            cursorclass=pymysql.cursors.DictCursor
        )

    def page(self, template, **data):
        return self.env.get_template(template).render(**data)

    def require_post(self):
        if cherrypy.request.method != 'POST':
            raise cherrypy.HTTPError(405, 'Use the form to submit this action.')


class MembersController(BaseController):
    @cherrypy.expose
    def index(self, search=''):
        db = self.db()
        try:
            with db.cursor() as cursor:
                if search:
                    term = '%' + search.strip() + '%'
                    cursor.execute(
                        'SELECT member_id, first_name, last_name, email, phone, date_joined FROM Members '
                        'WHERE first_name LIKE %s OR last_name LIKE %s OR email LIKE %s ORDER BY last_name, first_name',
                        (term, term, term)
                    )
                else:
                    cursor.execute(
                        'SELECT member_id, first_name, last_name, email, phone, date_joined '
                        'FROM Members ORDER BY last_name, first_name'
                    )
                members = cursor.fetchall()
            return self.page('Members.html', members=members, search=search)
        finally:
            db.close()

    @cherrypy.expose
    def add(self, first_name=None, last_name=None, email='', phone=''):
        self.require_post()
        first_name = (first_name or '').strip()
        last_name = (last_name or '').strip()
        if not first_name or not last_name:
            raise cherrypy.HTTPError(400, 'First and last name are required.')
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    'INSERT INTO Members (first_name, last_name, email, phone) VALUES (%s, %s, %s, %s)',
                    (first_name, last_name, (email or '').strip() or None, (phone or '').strip() or None)
                )
            db.commit()
        except pymysql.err.IntegrityError:
            db.rollback()
            raise cherrypy.HTTPError(409, 'That email address is already being used.')
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        raise cherrypy.HTTPRedirect('/members/')

    @cherrypy.expose
    def edit(self, member_id=None):
        try:
            member_id = int(member_id)
        except (TypeError, ValueError):
            raise cherrypy.HTTPError(400, 'Invalid member ID.')
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute('SELECT * FROM Members WHERE member_id=%s', (member_id,))
                member = cursor.fetchone()
            if not member:
                raise cherrypy.HTTPError(404, 'Member not found.')
            return self.page('EditMember.html', member=member)
        finally:
            db.close()

    @cherrypy.expose
    def update(self, member_id=None, first_name=None, last_name=None, email='', phone=''):
        self.require_post()
        try:
            member_id = int(member_id)
        except (TypeError, ValueError):
            raise cherrypy.HTTPError(400, 'Invalid member ID.')
        first_name = (first_name or '').strip()
        last_name = (last_name or '').strip()
        if not first_name or not last_name:
            raise cherrypy.HTTPError(400, 'First and last name are required.')
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    'UPDATE Members SET first_name=%s, last_name=%s, email=%s, phone=%s WHERE member_id=%s',
                    (first_name, last_name, (email or '').strip() or None, (phone or '').strip() or None, member_id)
                )
            db.commit()
        except pymysql.err.IntegrityError:
            db.rollback()
            raise cherrypy.HTTPError(409, 'That email address is already being used.')
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        raise cherrypy.HTTPRedirect('/members/')

    @cherrypy.expose
    def delete(self, member_id=None):
        self.require_post()
        try:
            member_id = int(member_id)
        except (TypeError, ValueError):
            raise cherrypy.HTTPError(400, 'Invalid member ID.')
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute('DELETE FROM Members WHERE member_id=%s', (member_id,))
            db.commit()
        except pymysql.err.IntegrityError:
            db.rollback()
            raise cherrypy.HTTPError(409, 'This member has memberships or class registrations and cannot be deleted.')
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        raise cherrypy.HTTPRedirect('/members/')


class MembershipsController(BaseController):
    @cherrypy.expose
    def index(self):
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute('SELECT plan_id, plan_name, duration_months, price, description FROM Membership_Plans ORDER BY price')
                plans = cursor.fetchall()
                cursor.execute('SELECT member_id, first_name, last_name FROM Members ORDER BY last_name, first_name')
                members = cursor.fetchall()
                cursor.execute(
                    "SELECT ms.membership_id, m.first_name, m.last_name, p.plan_name, ms.start_date, ms.end_date, "
                    "CASE WHEN ms.status='Cancelled' THEN 'Cancelled' WHEN ms.end_date < CURDATE() THEN 'Expired' ELSE 'Active' END AS display_status "
                    "FROM Memberships ms JOIN Members m ON ms.member_id=m.member_id "
                    "JOIN Membership_Plans p ON ms.plan_id=p.plan_id ORDER BY ms.end_date DESC"
                )
                memberships = cursor.fetchall()
            return self.page('Memberships.html', plans=plans, members=members, memberships=memberships)
        finally:
            db.close()

    @cherrypy.expose
    def add_plan(self, plan_name=None, duration_months=None, price=None, description=''):
        self.require_post()
        plan_name = (plan_name or '').strip()
        try:
            duration_months = int(duration_months)
            price = Decimal(price)
        except (TypeError, ValueError, InvalidOperation):
            raise cherrypy.HTTPError(400, 'Enter a valid plan duration and price.')
        if not plan_name or duration_months <= 0 or price < 0:
            raise cherrypy.HTTPError(400, 'Plan name, positive duration, and nonnegative price are required.')
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    'INSERT INTO Membership_Plans (plan_name, duration_months, price, description) VALUES (%s, %s, %s, %s)',
                    (plan_name, duration_months, price, (description or '').strip() or None)
                )
            db.commit()
        except pymysql.err.IntegrityError:
            db.rollback()
            raise cherrypy.HTTPError(409, 'A plan with that name already exists.')
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        raise cherrypy.HTTPRedirect('/memberships/')

    @cherrypy.expose
    def assign(self, member_id=None, plan_id=None, start_date=None):
        self.require_post()
        try:
            member_id = int(member_id)
            plan_id = int(plan_id)
            start = date.fromisoformat(start_date)
        except (TypeError, ValueError):
            raise cherrypy.HTTPError(400, 'Choose a member, plan, and valid start date.')
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute('SELECT duration_months FROM Membership_Plans WHERE plan_id=%s', (plan_id,))
                plan = cursor.fetchone()
                if not plan:
                    raise cherrypy.HTTPError(400, 'Membership plan not found.')
                month_index = start.month - 1 + plan['duration_months']
                year = start.year + month_index // 12
                month = month_index % 12 + 1
                end = date(year, month, min(start.day, calendar.monthrange(year, month)[1]))
                cursor.execute(
                    "INSERT INTO Memberships (member_id, plan_id, start_date, end_date, status) VALUES (%s, %s, %s, %s, 'Active')",
                    (member_id, plan_id, start, end)
                )
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        raise cherrypy.HTTPRedirect('/memberships/')


class PaymentsController(BaseController):
    @cherrypy.expose
    def index(self):
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    'SELECT ms.membership_id, m.first_name, m.last_name, p.plan_name '
                    'FROM Memberships ms JOIN Members m ON ms.member_id=m.member_id '
                    'JOIN Membership_Plans p ON ms.plan_id=p.plan_id ORDER BY m.last_name'
                )
                membership_options = cursor.fetchall()
                cursor.execute(
                    'SELECT pay.payment_id, m.first_name, m.last_name, p.plan_name, pay.payment_date, pay.amount, pay.payment_method, pay.payment_status '
                    'FROM Payments pay JOIN Memberships ms ON pay.membership_id=ms.membership_id '
                    'JOIN Members m ON ms.member_id=m.member_id JOIN Membership_Plans p ON ms.plan_id=p.plan_id '
                    'ORDER BY pay.payment_date DESC, pay.payment_id DESC'
                )
                payments = cursor.fetchall()
                cursor.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM Payments WHERE payment_status='Paid'")
                revenue = cursor.fetchone()['total']
            return self.page('Payments.html', membership_options=membership_options, payments=payments, total_revenue=revenue)
        finally:
            db.close()

    @cherrypy.expose
    def add(self, membership_id=None, amount=None, payment_date=None, payment_method=None, payment_status='Paid'):
        self.require_post()
        try:
            membership_id = int(membership_id)
            amount = Decimal(amount)
            paid_date = date.fromisoformat(payment_date)
        except (TypeError, ValueError, InvalidOperation):
            raise cherrypy.HTTPError(400, 'Enter a valid membership, amount, and payment date.')
        if amount < 0 or payment_method not in ('Cash', 'Card', 'Other') or payment_status not in ('Paid', 'Pending', 'Failed'):
            raise cherrypy.HTTPError(400, 'Check the payment amount, method, and status.')
        db = self.db()
        try:
            with db.cursor() as cursor:
                cursor.execute(
                    'INSERT INTO Payments (membership_id, payment_date, amount, payment_method, payment_status) VALUES (%s, %s, %s, %s, %s)',
                    (membership_id, paid_date, amount, payment_method, payment_status)
                )
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        raise cherrypy.HTTPRedirect('/payments/')


class MembersApp:
    def __init__(self):
        self.members = MembersController()
        self.memberships = MembershipsController()
        self.payments = PaymentsController()

    @cherrypy.expose
    def index(self):
        raise cherrypy.HTTPRedirect('/members/')


if __name__ == '__main__':
    config = {
        '/static': {
            'tools.staticdir.on': True,
            'tools.staticdir.dir': os.path.abspath('static')
        }
    }
    cherrypy.quickstart(MembersApp(), '/', config)