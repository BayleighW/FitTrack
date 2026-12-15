import os, calendar
from datetime import date
from decimal import Decimal, InvalidOperation
import cherrypy
import pymysql
from jinja2 import Environment, FileSystemLoader, select_autoescape

class MembersApp:
    def __init__(self, template_dir='Templates'):
        self.env = Environment(loader=FileSystemLoader(template_dir), autoescape=select_autoescape(['html']))
    def db(self):
        return pymysql.connect(host=os.getenv('DB_HOST','localhost'), user=os.getenv('DB_USER','gymflow'), password=os.environ['DB_PASSWORD'], database=os.getenv('DB_NAME','gymflow_demo'), cursorclass=pymysql.cursors.DictCursor)
    def page(self, name, **data):
        return self.env.get_template(name).render(**data)
    @cherrypy.expose
    def index(self):
        raise cherrypy.HTTPRedirect('/members/')
    @cherrypy.expose
    def members(self, search=''):
        db=self.db()
        try:
            with db.cursor() as c:
                if search:
                    q='%' + search + '%'
                    c.execute('SELECT member_id,first_name,last_name,email,phone FROM Members WHERE first_name LIKE %s OR last_name LIKE %s OR email LIKE %s ORDER BY last_name',(q,q,q))
                else:
                    c.execute('SELECT member_id,first_name,last_name,email,phone FROM Members ORDER BY last_name')
                rows=c.fetchall()
            return self.page('Members.html', members=rows, search=search)
        finally: db.close()
    @cherrypy.expose
    def add(self, first_name=None, last_name=None, email='', phone=''):
        if cherrypy.request.method != 'POST': raise cherrypy.HTTPError(405)
        if not first_name or not last_name: raise cherrypy.HTTPError(400,'First and last name are required')
        db=self.db()
        try:
            with db.cursor() as c: c.execute('INSERT INTO Members(first_name,last_name,email,phone) VALUES(%s,%s,%s,%s)',(first_name.strip(),last_name.strip(),email.strip() or None,phone.strip() or None))
            db.commit()
        except Exception: db.rollback(); raise
        finally: db.close()
        raise cherrypy.HTTPRedirect('/members/')
    @cherrypy.expose
    def delete(self, member_id=None):
        if cherrypy.request.method != 'POST': raise cherrypy.HTTPError(405)
        db=self.db()
        try:
            with db.cursor() as c: c.execute('DELETE FROM Members WHERE member_id=%s',(member_id,))
            db.commit()
        except pymysql.err.IntegrityError:
            db.rollback(); raise cherrypy.HTTPError(409,'Cannot delete a member with existing memberships or class registrations.')
        finally: db.close()
        raise cherrypy.HTTPRedirect('/members/')
    @cherrypy.expose
    def memberships(self):
        db=self.db()
        try:
            with db.cursor() as c:
                c.execute('SELECT plan_id,plan_name,duration_months,price,description FROM Membership_Plans ORDER BY price'); plans=c.fetchall()
                c.execute('SELECT member_id,first_name,last_name FROM Members ORDER BY last_name'); members=c.fetchall()
                c.execute("SELECT ms.membership_id,m.first_name,m.last_name,p.plan_name,ms.start_date,ms.end_date,CASE WHEN ms.status='Cancelled' THEN 'Cancelled' WHEN ms.end_date<CURDATE() THEN 'Expired' ELSE 'Active' END AS display_status FROM Memberships ms JOIN Members m ON ms.member_id=m.member_id JOIN Membership_Plans p ON ms.plan_id=p.plan_id ORDER BY ms.end_date DESC"); memberships=c.fetchall()
            return self.page('Memberships.html',plans=plans,members=members,memberships=memberships)
        finally: db.close()
    @cherrypy.expose
    def assign(self, member_id=None, plan_id=None, start_date=None):
        if cherrypy.request.method != 'POST': raise cherrypy.HTTPError(405)
        try: member_id=int(member_id); plan_id=int(plan_id); start=date.fromisoformat(start_date)
        except (TypeError,ValueError): raise cherrypy.HTTPError(400,'Choose a member, plan, and valid start date')
        db=self.db()
        try:
            with db.cursor() as c:
                c.execute('SELECT duration_months FROM Membership_Plans WHERE plan_id=%s',(plan_id,)); p=c.fetchone()
                if not p: raise cherrypy.HTTPError(400,'Membership plan not found')
                n=start.month-1+p['duration_months']; year=start.year+n//12; month=n%12+1; end=date(year,month,min(start.day,calendar.monthrange(year,month)[1]))
                c.execute("INSERT INTO Memberships(member_id,plan_id,start_date,end_date,status) VALUES(%s,%s,%s,%s,'Active')",(member_id,plan_id,start,end))
            db.commit()
        except Exception: db.rollback(); raise
        finally: db.close()
        raise cherrypy.HTTPRedirect('/memberships/')
    @cherrypy.expose
    def payments(self):
        db=self.db()
        try:
            with db.cursor() as c:
                c.execute('SELECT ms.membership_id,m.first_name,m.last_name,p.plan_name FROM Memberships ms JOIN Members m ON ms.member_id=m.member_id JOIN Membership_Plans p ON ms.plan_id=p.plan_id'); opts=c.fetchall()
                c.execute('SELECT pay.payment_id,m.first_name,m.last_name,p.plan_name,pay.payment_date,pay.amount,pay.payment_method,pay.payment_status FROM Payments pay JOIN Memberships ms ON pay.membership_id=ms.membership_id JOIN Members m ON ms.member_id=m.member_id JOIN Membership_Plans p ON ms.plan_id=p.plan_id ORDER BY pay.payment_date DESC'); payments=c.fetchall()
                c.execute("SELECT COALESCE(SUM(amount),0) AS total FROM Payments WHERE payment_status='Paid'"); revenue=c.fetchone()['total']
            return self.page('Payments.html',membership_options=opts,payments=payments,total_revenue=revenue)
        finally: db.close()
    @cherrypy.expose
    def add_payment(self,membership_id=None,amount=None,payment_date=None,payment_method=None,payment_status='Paid'):
        if cherrypy.request.method != 'POST': raise cherrypy.HTTPError(405)
        try: membership_id=int(membership_id); amount=Decimal(amount); paid=date.fromisoformat(payment_date)
        except (TypeError,ValueError,InvalidOperation): raise cherrypy.HTTPError(400,'Enter valid payment details')
        if amount<0 or payment_method not in ('Cash','Card','Other') or payment_status not in ('Paid','Pending','Failed'): raise cherrypy.HTTPError(400,'Invalid payment details')
        db=self.db()
        try:
            with db.cursor() as c: c.execute('INSERT INTO Payments(membership_id,payment_date,amount,payment_method,payment_status) VALUES(%s,%s,%s,%s,%s)',(membership_id,paid,amount,payment_method,payment_status))
            db.commit()
        except Exception: db.rollback(); raise
        finally: db.close()
        raise cherrypy.HTTPRedirect('/payments/')
