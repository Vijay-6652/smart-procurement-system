"""
seed.py — Database seeder for ProcureSphere
Run this once to populate the database with initial data:
    python seed.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.extensions import db
from app.models import (
    User, Department, Category, Supplier,
    Role, SupplierStatus
)


def seed():
    app = create_app()
    with app.app_context():
        # ── Create all tables ───────────────────────────────────────────
        db.create_all()

        # ── Categories ─────────────────────────────────────────────────
        categories_data = [
            {'name': 'IT & Technology',        'code': 'IT'},
            {'name': 'Office Supplies',         'code': 'OFFICE'},
            {'name': 'Furniture & Fixtures',    'code': 'FURN'},
            {'name': 'Electrical & Hardware',   'code': 'ELEC'},
            {'name': 'Stationery',              'code': 'STAT'},
            {'name': 'Printing & Marketing',    'code': 'PRINT'},
            {'name': 'Logistics & Transport',   'code': 'LOGIS'},
            {'name': 'Maintenance & Repairs',   'code': 'MAINT'},
            {'name': 'Catering & Pantry',       'code': 'CATER'},
            {'name': 'Software & Licenses',     'code': 'SW'},
        ]
        cats = {}
        for c in categories_data:
            existing = Category.query.filter_by(code=c['code']).first()
            if not existing:
                cat = Category(name=c['name'], code=c['code'])
                db.session.add(cat)
                db.session.flush()
                cats[c['code']] = cat
                print(f"  [+] Category: {c['name']}")
            else:
                cats[c['code']] = existing
                print(f"  [~] Category already exists: {c['name']}")

        db.session.commit()

        # ── Departments ────────────────────────────────────────────────
        departments_data = [
            {'name': 'Administration',      'code': 'ADMIN',    'budget': 500000},
            {'name': 'Information Technology', 'code': 'IT',    'budget': 2000000},
            {'name': 'Human Resources',     'code': 'HR',       'budget': 800000},
            {'name': 'Finance & Accounts',  'code': 'FIN',      'budget': 1000000},
            {'name': 'Operations',          'code': 'OPS',      'budget': 1500000},
            {'name': 'Marketing',           'code': 'MKT',      'budget': 700000},
            {'name': 'Research & Development', 'code': 'RND',   'budget': 3000000},
            {'name': 'Procurement',         'code': 'PROC',     'budget': 500000},
            {'name': 'Legal & Compliance',  'code': 'LEGAL',    'budget': 400000},
            {'name': 'Facilities Management', 'code': 'FAC',    'budget': 600000},
        ]
        depts = {}
        for d in departments_data:
            existing = Department.query.filter_by(code=d['code']).first()
            if not existing:
                dept = Department(
                    name=d['name'],
                    code=d['code'],
                    budget=d['budget'],
                    used_budget=0,
                    is_active=True
                )
                db.session.add(dept)
                db.session.flush()
                depts[d['code']] = dept
                print(f"  [+] Department: {d['name']} (Budget: Rs.{d['budget']:,})")
            else:
                depts[d['code']] = existing
                print(f"  [~] Department already exists: {d['name']}")

        db.session.commit()

        # ── Users ──────────────────────────────────────────────────────
        users_data = [
            {
                'email': 'admin@procuresphere.com',
                'full_name': 'System Administrator',
                'role': Role.ADMIN,
                'password': 'Admin@123',
                'phone': '9800000001',
                'dept_code': None,
            },
            {
                'email': 'dept@procuresphere.com',
                'full_name': 'Ravi Sharma',
                'role': Role.DEPARTMENT_USER,
                'password': 'Dept@1234',
                'phone': '9800000002',
                'dept_code': 'IT',
            },
            {
                'email': 'dept2@procuresphere.com',
                'full_name': 'Priya Nair',
                'role': Role.DEPARTMENT_USER,
                'password': 'Dept@1234',
                'phone': '9800000006',
                'dept_code': 'HR',
            },
            {
                'email': 'approver@procuresphere.com',
                'full_name': 'Sunita Verma',
                'role': Role.APPROVER,
                'password': 'Approver@123',
                'phone': '9800000003',
                'dept_code': None,
            },
            {
                'email': 'procurement@procuresphere.com',
                'full_name': 'Arjun Mehta',
                'role': Role.PROCUREMENT_OFFICER,
                'password': 'Proc@1234',
                'phone': '9800000004',
                'dept_code': 'PROC',
            },
            {
                'email': 'supplier@acme.com',
                'full_name': 'Rajesh Kumar',
                'role': Role.SUPPLIER,
                'password': 'Supplier@123',
                'phone': '9800000005',
                'dept_code': None,
            },
        ]

        created_users = {}
        for u in users_data:
            existing = User.query.filter_by(email=u['email']).first()
            if not existing:
                user = User(
                    email=u['email'],
                    full_name=u['full_name'],
                    role=u['role'],
                    phone=u['phone'],
                    is_active=True
                )
                user.set_password(u['password'])
                if u['dept_code'] and u['dept_code'] in depts:
                    user.department_id = depts[u['dept_code']].id
                db.session.add(user)
                db.session.flush()
                created_users[u['email']] = user
                print(f"  [+] User: {u['full_name']} ({u['role']}) -> {u['email']} / {u['password']}")
            else:
                created_users[u['email']] = existing
                print(f"  [~] User already exists: {u['email']}")

        db.session.commit()

        # ── Supplier Profile ───────────────────────────────────────────
        supplier_user = created_users.get('supplier@acme.com')
        if supplier_user and not Supplier.query.filter_by(user_id=supplier_user.id).first():
            supplier = Supplier(
                user_id=supplier_user.id,
                company_name='ACME Supplies Pvt. Ltd.',
                gst_id='27AABCU9603R1ZX',
                contact_person='Rajesh Kumar',
                email='supplier@acme.com',
                phone='9800000005',
                address='Plot 12, Industrial Area, Pune - 411001',
                bank_name='State Bank of India',
                bank_account='00112233445566',
                bank_ifsc='SBIN0001234',
                status=SupplierStatus.ACTIVE,
                overall_score=4.2
            )
            if 'IT' in cats:
                supplier.category_id = cats['IT'].id
            db.session.add(supplier)
            db.session.commit()
            print(f"  [+] Supplier profile: ACME Supplies Pvt. Ltd.")
        else:
            print(f"  [~] Supplier profile already exists.")

        print("\n" + "="*60)
        print("SEED COMPLETE! ProcureSphere is ready.")
        print("="*60)
        print("\nLogin credentials:")
        print("  Admin          -> admin@procuresphere.com      / Admin@123")
        print("  Department     -> dept@procuresphere.com       / Dept@1234")
        print("  Approver       -> approver@procuresphere.com   / Approver@123")
        print("  Procurement    -> procurement@procuresphere.com / Proc@1234")
        print("  Supplier       -> supplier@acme.com            / Supplier@123")
        print("\nDepartments created:", len([d for d in departments_data]))
        print("Categories created: ", len([c for c in categories_data]))
        print("="*60)


if __name__ == '__main__':
    seed()
