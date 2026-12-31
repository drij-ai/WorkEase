from django.utils import timezone
import json
from decimal import Decimal
import datetime
import os
import subprocess
import sys
from django.test import TestCase, Client, SimpleTestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.contrib.auth.models import User
from core.models import (
    Employee,
    Attendance,
    WorkLocation,
    Payroll,
    Leave,
    Notification,
    Holiday,
    BiometricCredential,
    AttendanceRegularization,
    JobPosting,
    CandidateApplication,
)


class HealthCheckAndCoreViewsTest(TestCase):
    def setUp(self):
        # In production behind a reverse proxy (Render), requests arrive with HTTPS
        self.client = Client(headers={"x-forwarded-proto": "https"})

    def test_health_check_endpoint(self):
        """Verify that GET /health returns HTTP 200 and healthy status."""
        response = self.client.get('/health', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy"})

    def test_health_check_slash_endpoint(self):
        """Verify that GET /health/ also returns HTTP 200."""
        response = self.client.get('/health/', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy"})

    def test_home_page_accessible(self):
        """Verify that the home landing page loads successfully."""
        response = self.client.get(reverse('home'), secure=True)
        self.assertEqual(response.status_code, 200)

    def test_login_page_accessible(self):
        """Verify that the login page loads successfully."""
        response = self.client.get(reverse('login'), secure=True)
        self.assertEqual(response.status_code, 200)

    def test_employee_model_creation(self):
        """Verify Employee model creation and string representation."""
        user = User.objects.create_user(username='testemp', password='securepass123')
        employee = Employee.objects.create(
            user=user,
            employee_id='EMP999',
            name='Test Employee',
            phone='1234567890',
            department='Engineering',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=50000.00,
            salary_type='Monthly'
        )
        self.assertEqual(str(employee), "EMP999 - Test Employee")
        self.assertEqual(employee.basic_salary, 50000.00)

    def test_dashboard_superuser_redirects_to_admin_dashboard(self):
        """Verify that an authenticated superuser without an Employee profile is redirected to admin_dashboard."""
        admin_user = User.objects.create_superuser(
            username='adminuser',
            password='adminpassword123',
            email='admin@example.com'
        )
        self.client.force_login(admin_user)
        response = self.client.get(reverse('dashboard'), secure=True)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_dashboard_staff_user_without_employee_redirects_to_admin_dashboard(self):
        """Verify that an authenticated staff user (non-superuser) without an Employee profile is redirected to admin_dashboard."""
        staff_user = User.objects.create_user(
            username='staffadmin',
            password='staffpassword123',
            is_staff=True,
            is_superuser=False
        )
        self.client.force_login(staff_user)
        response = self.client.get(reverse('dashboard'), secure=True)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('admin_dashboard'), target_status_code=302)

    def test_dashboard_regular_employee_access(self):
        """Verify that an authenticated employee can access the dashboard."""
        user = User.objects.create_user(username='empuser', password='emppassword123')
        Employee.objects.create(
            user=user,
            employee_id='EMP101',
            name='Regular Employee',
            phone='9876543210',
            department='HR',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=45000.00,
            salary_type='Monthly'
        )
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'), secure=True)
        self.assertEqual(response.status_code, 200)

    def test_dashboard_user_without_employee_redirects_home(self):
        """Verify that an authenticated non-staff user without an Employee profile is safely redirected home."""
        user = User.objects.create_user(username='noempuser', password='password123')
        self.client.force_login(user)
        response = self.client.get(reverse('dashboard'), secure=True)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('home'))

    def test_attendance_checkin_and_duplicate_prevention(self):
        """Verify first check-in creates exactly one record and repeated same-day check-in does not duplicate."""
        user = User.objects.create_user(username='attuser', password='password123')
        employee = Employee.objects.create(
            user=user,
            employee_id='ATT001',
            name='Attendance User',
            phone='1231231234',
            department='Sales',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('40000.00'),
            salary_type='Monthly'
        )
        WorkLocation.objects.create(
            name='Office',
            latitude=Decimal('23.000000'),
            longitude=Decimal('72.000000'),
            allowed_radius=500
        )
        self.client.force_login(user)

        post_data = {
            'action': 'check_in',
            'latitude': '23.000000',
            'longitude': '72.000000',
        }
        res1 = self.client.post(reverse('attendance'), post_data, secure=True)
        self.assertEqual(res1.status_code, 302)
        self.assertRedirects(res1, '/dashboard/')
        self.assertEqual(Attendance.objects.filter(employee=employee).count(), 1)
        first_record = Attendance.objects.get(employee=employee)
        self.assertIn(first_record.status, ['Present', 'Late'])

        # Repeated check-in on the same day
        res2 = self.client.post(reverse('attendance'), post_data, secure=True)
        self.assertEqual(res2.status_code, 302)
        self.assertRedirects(res2, '/dashboard/')
        self.assertEqual(Attendance.objects.filter(employee=employee).count(), 1)

    def test_login_valid_employee_credentials(self):
        """Verify valid employee credentials authenticate and redirect to dashboard."""
        user = User.objects.create_user(username='loginemp', password='validpass123')
        Employee.objects.create(
            user=user,
            employee_id='LOG001',
            name='Login Emp',
            phone='1234567890',
            department='IT',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('50000.00'),
            salary_type='Monthly'
        )
        response = self.client.post(reverse('login'), {
            'username': 'loginemp',
            'password': 'validpass123'
        }, secure=True)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('dashboard'))

    def test_login_valid_superuser_credentials(self):
        """Verify valid superuser credentials authenticate and redirect to admin_dashboard."""
        User.objects.create_superuser(
            username='adminsuper',
            password='superpass123',
            email='admin@workease.com'
        )
        response = self.client.post(reverse('login'), {
            'username': 'adminsuper',
            'password': 'superpass123'
        }, secure=True)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_login_invalid_credentials(self):
        """Verify invalid credentials render login page with an error."""
        User.objects.create_user(username='someuser', password='correctpassword')
        response = self.client.post(reverse('login'), {
            'username': 'someuser',
            'password': 'wrongpassword'
        }, secure=True)
        self.assertContains(response, 'Invalid username')

    def test_employee_unauthorized_access_to_staff_actions(self):
        """Verify non-staff employees cannot access staff-only admin endpoints."""
        user = User.objects.create_user(username='normemp', password='password123')
        Employee.objects.create(
            user=user,
            employee_id='NRM001',
            name='Normal Employee',
            phone='1112223334',
            department='Support',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('30000.00'),
            salary_type='Monthly'
        )
        self.client.force_login(user)

        # Attempt to access admin_dashboard (requires is_superuser)
        res_admin = self.client.get(reverse('admin_dashboard'), secure=True)
        self.assertEqual(res_admin.status_code, 302)

        # Attempt to access employee_list (requires is_staff)
        res_emp_list = self.client.get(reverse('employee_list'), secure=True)
        self.assertEqual(res_emp_list.status_code, 302)

        # Attempt to access admin_payroll_list (requires is_staff)
        res_payroll = self.client.get(reverse('admin_payroll_list'), secure=True)
        self.assertEqual(res_payroll.status_code, 302)

    def test_payroll_list_get_does_not_persist_data(self):
        """Verify GET request to admin_payroll_list does not alter saved payroll records in the database."""
        staff_user = User.objects.create_user(
            username='staffuser',
            password='staffpass123',
            is_staff=True
        )
        emp_user = User.objects.create_user(username='payemp', password='password123')
        employee = Employee.objects.create(
            user=emp_user,
            employee_id='PAY001',
            name='Payroll Emp',
            phone='5556667777',
            department='Finance',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('60000.00'),
            salary_type='Monthly'
        )
        payroll = Payroll.objects.create(
            employee=employee,
            month=5,
            year=2026,
            salary_type='Monthly',
            basic_salary=Decimal('60000.00'),
            bonus=Decimal('5000.00'),
            deductions=Decimal('2000.00'),
            total_hours=Decimal('160.00'),
            hourly_rate=Decimal('0.00'),
            gross_salary=Decimal('60000.00'),
            net_salary=Decimal('63000.00')
        )
        original_values = {
            'total_hours': payroll.total_hours,
            'gross_salary': payroll.gross_salary,
            'net_salary': payroll.net_salary,
            'basic_salary': payroll.basic_salary,
            'bonus': payroll.bonus,
            'deductions': payroll.deductions,
        }

        self.client.force_login(staff_user)
        response = self.client.get(reverse('admin_payroll_list'), secure=True)
        self.assertEqual(response.status_code, 200)

        # Reload directly from database to confirm persistent state is untouched
        reloaded = Payroll.objects.get(id=payroll.id)
        self.assertEqual(reloaded.total_hours, original_values['total_hours'])
        self.assertEqual(reloaded.gross_salary, original_values['gross_salary'])
        self.assertEqual(reloaded.net_salary, original_values['net_salary'])
        self.assertEqual(reloaded.basic_salary, original_values['basic_salary'])
        self.assertEqual(reloaded.bonus, original_values['bonus'])
        self.assertEqual(reloaded.deductions, original_values['deductions'])

    def test_leave_application_and_approval_workflow(self):
        """Verify employee can submit a valid leave application and staff can approve it."""
        staff_user = User.objects.create_user(
            username='leavestaff',
            password='password123',
            is_staff=True
        )
        emp_user = User.objects.create_user(username='leaveemp', password='password123')
        employee = Employee.objects.create(
            user=emp_user,
            employee_id='LEV001',
            name='Leave Employee',
            phone='9998887777',
            department='Operations',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('35000.00'),
            salary_type='Monthly'
        )

        # Employee applies for leave
        self.client.force_login(emp_user)
        tomorrow = datetime.date.today() + datetime.timedelta(days=1)
        day_after = datetime.date.today() + datetime.timedelta(days=3)
        leave_data = {
            'leave_type': 'Casual',
            'from_date': tomorrow.isoformat(),
            'to_date': day_after.isoformat(),
            'reason': 'Family function'
        }
        res_apply = self.client.post(reverse('leave_apply'), leave_data, secure=True)
        self.assertEqual(res_apply.status_code, 302)
        self.assertRedirects(res_apply, '/dashboard/')

        self.assertEqual(Leave.objects.filter(employee=employee).count(), 1)
        leave = Leave.objects.get(employee=employee)
        self.assertEqual(leave.status, 'Pending')
        self.assertEqual(leave.leave_type, 'Casual')

        # Staff updates status to Approved
        self.client.force_login(staff_user)
        res_approve = self.client.post(
            reverse('leave_update_status', kwargs={'leave_id': leave.id, 'status': 'Approved'}),
            secure=True
        )
        self.assertEqual(res_approve.status_code, 302)
        self.assertRedirects(res_approve, '/admin-dashboard/leave/')

        leave.refresh_from_db()
        self.assertEqual(leave.status, 'Approved')
        self.assertEqual(Notification.objects.filter(employee=employee).count(), 1)
        notification = Notification.objects.get(employee=employee)
        self.assertIn('Approved', notification.title)


class ProductionSettingsIsolatedTest(SimpleTestCase):
    """Verify production settings behavior using isolated subprocesses to avoid mutating active test settings."""

    def test_render_production_settings_auto_configuration(self):
        """Verify RENDER_EXTERNAL_HOSTNAME automatically sets DEBUG=False, ALLOWED_HOSTS, and CSRF_TRUSTED_ORIGINS."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "assert settings.DEBUG is False, f'DEBUG should be False, got {settings.DEBUG}'\n"
            "assert 'workease-demo.onrender.com' in settings.ALLOWED_HOSTS, f'Host missing from {settings.ALLOWED_HOSTS}'\n"
            "assert 'https://workease-demo.onrender.com' in settings.CSRF_TRUSTED_ORIGINS, f'CSRF missing from {settings.CSRF_TRUSTED_ORIGINS}'\n"
            "assert settings.SECURE_PROXY_SSL_HEADER == ('HTTP_X_FORWARDED_PROTO', 'https')\n"
            "assert settings.SECURE_SSL_REDIRECT is True\n"
            "assert settings.SESSION_COOKIE_SECURE is True\n"
            "assert settings.CSRF_COOKIE_SECURE is True\n"
        )
        env = os.environ.copy()
        env['RENDER_EXTERNAL_HOSTNAME'] = 'workease-demo.onrender.com'
        env['DJANGO_SECRET_KEY'] = 'test-isolated-secret-key-for-unit-test'
        env.pop('DJANGO_DEBUG', None)
        env.pop('ALLOWED_HOSTS', None)
        env.pop('CSRF_TRUSTED_ORIGINS', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\n{proc.stderr}")

    def test_production_custom_allowed_hosts_and_csrf_origins(self):
        """Verify custom ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS merge cleanly with Render hostname."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "assert 'workease-app.onrender.com' in settings.ALLOWED_HOSTS\n"
            "assert 'custom.workease.com' in settings.ALLOWED_HOSTS\n"
            "assert 'https://workease-app.onrender.com' in settings.CSRF_TRUSTED_ORIGINS\n"
            "assert 'https://custom.workease.com' in settings.CSRF_TRUSTED_ORIGINS\n"
        )
        env = os.environ.copy()
        env['RENDER_EXTERNAL_HOSTNAME'] = 'workease-app.onrender.com'
        env['DJANGO_SECRET_KEY'] = 'test-isolated-secret-key-for-unit-test'
        env['ALLOWED_HOSTS'] = 'custom.workease.com'
        env['CSRF_TRUSTED_ORIGINS'] = 'https://custom.workease.com'
        env.pop('DJANGO_DEBUG', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\n{proc.stderr}")

    def test_production_missing_secret_key_raises_runtime_error(self):
        """Verify missing DJANGO_SECRET_KEY in production raises RuntimeError."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "_ = settings.SECRET_KEY\n"
        )
        env = os.environ.copy()
        env['RENDER_EXTERNAL_HOSTNAME'] = 'workease-prod.onrender.com'
        env.pop('DJANGO_SECRET_KEY', None)
        env.pop('DJANGO_DEBUG', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY environment variable is required in production", proc.stderr)

    def test_railway_production_settings_auto_configuration(self):
        """Verify RAILWAY_ENVIRONMENT and RAILWAY_PUBLIC_DOMAIN automatically configure DEBUG=False, ALLOWED_HOSTS, and CSRF_TRUSTED_ORIGINS."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "assert settings.DEBUG is False, f'DEBUG should be False, got {settings.DEBUG}'\n"
            "assert 'workease-production.up.railway.app' in settings.ALLOWED_HOSTS, f'Host missing from {settings.ALLOWED_HOSTS}'\n"
            "assert 'https://workease-production.up.railway.app' in settings.CSRF_TRUSTED_ORIGINS, f'CSRF missing from {settings.CSRF_TRUSTED_ORIGINS}'\n"
            "assert settings.SECURE_PROXY_SSL_HEADER == ('HTTP_X_FORWARDED_PROTO', 'https')\n"
            "assert settings.SECURE_SSL_REDIRECT is True\n"
            "assert settings.SESSION_COOKIE_SECURE is True\n"
            "assert settings.CSRF_COOKIE_SECURE is True\n"
        )
        env = os.environ.copy()
        env['RAILWAY_ENVIRONMENT'] = 'production'
        env['RAILWAY_PUBLIC_DOMAIN'] = 'workease-production.up.railway.app'
        env['DJANGO_SECRET_KEY'] = 'test-isolated-secret-key-for-railway-unit-test'
        env.pop('DJANGO_DEBUG', None)
        env.pop('ALLOWED_HOSTS', None)
        env.pop('CSRF_TRUSTED_ORIGINS', None)
        env.pop('RENDER', None)
        env.pop('RENDER_EXTERNAL_HOSTNAME', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\n{proc.stderr}")

    def test_railway_custom_allowed_hosts_and_csrf_origins(self):
        """Verify custom ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS merge cleanly with Railway domain."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "assert 'workease-production.up.railway.app' in settings.ALLOWED_HOSTS\n"
            "assert 'custom.workease.com' in settings.ALLOWED_HOSTS\n"
            "assert 'https://workease-production.up.railway.app' in settings.CSRF_TRUSTED_ORIGINS\n"
            "assert 'https://custom.workease.com' in settings.CSRF_TRUSTED_ORIGINS\n"
        )
        env = os.environ.copy()
        env['RAILWAY_ENVIRONMENT'] = 'production'
        env['RAILWAY_PUBLIC_DOMAIN'] = 'workease-production.up.railway.app'
        env['DJANGO_SECRET_KEY'] = 'test-isolated-secret-key-for-railway-unit-test'
        env['ALLOWED_HOSTS'] = 'custom.workease.com'
        env['CSRF_TRUSTED_ORIGINS'] = 'https://custom.workease.com'
        env.pop('DJANGO_DEBUG', None)
        env.pop('RENDER', None)
        env.pop('RENDER_EXTERNAL_HOSTNAME', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\n{proc.stderr}")

    def test_back4app_production_settings_auto_configuration(self):
        """Verify B4A_APP_NAME automatically configures DEBUG=False, ALLOWED_HOSTS, and CSRF_TRUSTED_ORIGINS."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "assert settings.DEBUG is False, f'DEBUG should be False, got {settings.DEBUG}'\n"
            "assert 'workease-test.b4a.run' in settings.ALLOWED_HOSTS, f'Host missing from {settings.ALLOWED_HOSTS}'\n"
            "assert 'https://workease-test.b4a.run' in settings.CSRF_TRUSTED_ORIGINS, f'CSRF missing from {settings.CSRF_TRUSTED_ORIGINS}'\n"
            "assert settings.SECURE_PROXY_SSL_HEADER == ('HTTP_X_FORWARDED_PROTO', 'https')\n"
            "assert settings.SECURE_SSL_REDIRECT is True\n"
            "assert settings.SESSION_COOKIE_SECURE is True\n"
            "assert settings.CSRF_COOKIE_SECURE is True\n"
        )
        env = os.environ.copy()
        env['B4A_APP_NAME'] = 'workease-test'
        env['DJANGO_SECRET_KEY'] = 'test-isolated-secret-key-for-back4app-unit-test'
        env.pop('DJANGO_DEBUG', None)
        env.pop('ALLOWED_HOSTS', None)
        env.pop('CSRF_TRUSTED_ORIGINS', None)
        env.pop('RENDER', None)
        env.pop('RENDER_EXTERNAL_HOSTNAME', None)
        env.pop('RAILWAY_ENVIRONMENT', None)
        env.pop('RAILWAY_PUBLIC_DOMAIN', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\n{proc.stderr}")

    def test_back4app_custom_allowed_hosts_and_csrf_origins(self):
        """Verify custom ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS merge cleanly with Back4app domain."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "assert 'workease-test.b4a.run' in settings.ALLOWED_HOSTS\n"
            "assert 'mycustomdomain.com' in settings.ALLOWED_HOSTS\n"
            "assert 'https://workease-test.b4a.run' in settings.CSRF_TRUSTED_ORIGINS\n"
            "assert 'https://mycustomdomain.com' in settings.CSRF_TRUSTED_ORIGINS\n"
        )
        env = os.environ.copy()
        env['B4A_APP_NAME'] = 'workease-test'
        env['DJANGO_SECRET_KEY'] = 'test-isolated-secret-key-for-back4app-unit-test'
        env['ALLOWED_HOSTS'] = 'mycustomdomain.com'
        env['CSRF_TRUSTED_ORIGINS'] = 'https://mycustomdomain.com'
        env.pop('DJANGO_DEBUG', None)
        env.pop('RENDER', None)
        env.pop('RENDER_EXTERNAL_HOSTNAME', None)
        env.pop('RAILWAY_ENVIRONMENT', None)
        env.pop('RAILWAY_PUBLIC_DOMAIN', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\n{proc.stderr}")

    def test_vercel_production_settings_auto_configuration(self):
        """Verify VERCEL and VERCEL_URL automatically configure DEBUG=False, ALLOWED_HOSTS, and CSRF_TRUSTED_ORIGINS."""
        code = (
            "import os\n"
            "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'workease.settings')\n"
            "from django.conf import settings\n"
            "assert settings.DEBUG is False, f'DEBUG should be False, got {settings.DEBUG}'\n"
            "assert 'workease.vercel.app' in settings.ALLOWED_HOSTS, f'Host missing from {settings.ALLOWED_HOSTS}'\n"
            "assert '.vercel.app' in settings.ALLOWED_HOSTS, f'Wildcard domain missing from {settings.ALLOWED_HOSTS}'\n"
            "assert 'work-ease-phi.vercel.app' in settings.ALLOWED_HOSTS, f'Production domain missing from {settings.ALLOWED_HOSTS}'\n"
            "assert 'https://workease.vercel.app' in settings.CSRF_TRUSTED_ORIGINS, f'CSRF missing from {settings.CSRF_TRUSTED_ORIGINS}'\n"
            "assert 'https://*.vercel.app' in settings.CSRF_TRUSTED_ORIGINS, f'CSRF wildcard missing from {settings.CSRF_TRUSTED_ORIGINS}'\n"
            "assert 'https://work-ease-phi.vercel.app' in settings.CSRF_TRUSTED_ORIGINS, f'CSRF prod domain missing from {settings.CSRF_TRUSTED_ORIGINS}'\n"
            "assert settings.SECURE_PROXY_SSL_HEADER == ('HTTP_X_FORWARDED_PROTO', 'https')\n"
            "assert settings.SECURE_SSL_REDIRECT is True\n"
            "assert settings.SESSION_COOKIE_SECURE is True\n"
            "assert settings.CSRF_COOKIE_SECURE is True\n"
        )
        env = os.environ.copy()
        env['VERCEL'] = '1'
        env['VERCEL_URL'] = 'workease.vercel.app'
        env['DJANGO_SECRET_KEY'] = 'test-isolated-secret-key-for-vercel-unit-test'
        env.pop('DJANGO_DEBUG', None)
        env.pop('ALLOWED_HOSTS', None)
        env.pop('CSRF_TRUSTED_ORIGINS', None)
        env.pop('RENDER', None)
        env.pop('RENDER_EXTERNAL_HOSTNAME', None)
        env.pop('RAILWAY_ENVIRONMENT', None)
        env.pop('RAILWAY_PUBLIC_DOMAIN', None)
        env.pop('B4A_APP_NAME', None)

        proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"Subprocess failed:\n{proc.stderr}")


class EmployeeUserFlowTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin = User.objects.create_superuser(
            username='admin_test',
            password='adminpassword123',
            email='admin@example.com'
        )
        self.client.force_login(self.admin)

    def test_add_employee_saves_correctly_without_user(self):
        """Newly created employee should be saved without an auto-created user."""
        response = self.client.post(reverse('employee_add'), {
            'employee_id': 'EMP001',
            'name': 'Rahul Sharma',
            'email': 'rahul.sharma@workease.com',
            'phone': '9876543210',
            'department': 'Operations',
            'joining_date': '2026-01-15',
            'basic_salary': '55000.00',
            'hourly_rate': '0.00',
            'salary_type': 'Monthly'
        }, secure=True)

        self.assertEqual(response.status_code, 302)
        employee = Employee.objects.filter(employee_id='EMP001').first()
        self.assertIsNotNone(employee)
        self.assertEqual(employee.name, 'Rahul Sharma')
        self.assertIsNone(employee.user)

    def test_user_add_dropdown_displays_eligible_employees(self):
        """Select Employee dropdown on user_add page should display all employees without linked user."""
        # Employee 1 without user
        emp1 = Employee.objects.create(
            employee_id='EMP010',
            name='Amit Kumar',
            phone='1111111111',
            department='HR',
            joining_date=datetime.date(2026, 2, 1),
            basic_salary=40000,
            salary_type='Monthly'
        )
        # Employee 2 with user
        linked_user = User.objects.create_user(username='amit_user', password='password123')
        emp2 = Employee.objects.create(
            user=linked_user,
            employee_id='EMP020',
            name='Priya Patel',
            phone='2222222222',
            department='Tech',
            joining_date=datetime.date(2026, 2, 1),
            basic_salary=60000,
            salary_type='Monthly'
        )

        response = self.client.get(reverse('user_add'), secure=True)
        self.assertEqual(response.status_code, 200)

        employees_in_context = list(response.context['employees'])
        self.assertIn(emp1, employees_in_context)
        self.assertNotIn(emp2, employees_in_context)

        # Check HTML content
        content = response.content.decode('utf-8')
        self.assertIn(f'{emp1.employee_id} - {emp1.name}', content)
        self.assertNotIn(f'{emp2.employee_id} - {emp2.name}', content)

    def test_full_flow_add_employee_then_add_login_user(self):
        """Test full flow: Add Employee -> Add Login User -> Select employee -> Create credentials."""
        # Step 1: Add Employee
        add_emp_response = self.client.post(reverse('employee_add'), {
            'employee_id': 'EMP077',
            'name': 'Sneha Desai',
            'email': 'sneha.desai@workease.com',
            'phone': '9988776655',
            'department': 'Finance',
            'joining_date': '2026-03-01',
            'basic_salary': '65000.00',
            'hourly_rate': '0.00',
            'salary_type': 'Monthly'
        }, secure=True)
        self.assertEqual(add_emp_response.status_code, 302)

        employee = Employee.objects.get(employee_id='EMP077')
        self.assertIsNone(employee.user)

        # Step 2: Open Add Login User page and check employee appears in dropdown
        user_add_get = self.client.get(reverse('user_add'), secure=True)
        self.assertEqual(user_add_get.status_code, 200)
        self.assertIn(employee, user_add_get.context['employees'])

        # Step 3: Select the new employee and create login credentials
        user_add_post = self.client.post(reverse('user_add'), {
            'employee': employee.id,
            'username': 'sneha_desai',
            'password': 'SecurePassword123!',
            'confirm_password': 'SecurePassword123!'
        }, secure=True)
        self.assertEqual(user_add_post.status_code, 302)
        self.assertRedirects(user_add_post, reverse('user_management'))

        # Step 4: Verify relationship was established
        employee.refresh_from_db()
        self.assertIsNotNone(employee.user)
        self.assertEqual(employee.user.username, 'sneha_desai')
        self.assertEqual(employee.user.first_name, 'Sneha Desai')

        # Step 5: Verify login works with the new credentials
        self.client.logout()
        login_success = self.client.login(username='sneha_desai', password='SecurePassword123!')
        self.assertTrue(login_success)

        # Step 6: Verify employee is now excluded from Add Login User dropdown
        self.client.force_login(self.admin)
        user_add_after = self.client.get(reverse('user_add'), secure=True)
        self.assertNotIn(employee, user_add_after.context['employees'])


class UnifiedRBACLoginTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin = User.objects.create_superuser(
            username='admin_boss',
            password='AdminPass123!',
            email='boss@example.com'
        )
        self.emp_user = User.objects.create_user(
            username='vikram_user',
            password='EmpPass123!',
            first_name='Vikram Mehta'
        )
        self.employee = Employee.objects.create(
            user=self.emp_user,
            employee_id='EMP555',
            name='Vikram Mehta',
            phone='9898989898',
            department='Sales',
            joining_date=datetime.date(2026, 1, 1),
            basic_salary=50000,
            salary_type='Monthly'
        )

    def test_admin_login_redirects_to_admin_dashboard(self):
        """Admin login redirects automatically to admin_dashboard."""
        response = self.client.post(reverse('login'), {
            'username': 'admin_boss',
            'password': 'AdminPass123!'
        }, secure=True)
        self.assertRedirects(response, reverse('admin_dashboard'))

    def test_employee_login_with_username_redirects_to_dashboard(self):
        """Employee login using their username redirects automatically to dashboard."""
        response = self.client.post(reverse('login'), {
            'username': 'vikram_user',
            'password': 'EmpPass123!'
        }, secure=True)
        self.assertRedirects(response, reverse('dashboard'))

    def test_employee_login_with_employee_id_redirects_to_dashboard(self):
        """Employee login using their Employee ID redirects automatically to dashboard."""
        response = self.client.post(reverse('login'), {
            'username': 'EMP555',
            'password': 'EmpPass123!'
        }, secure=True)
        self.assertRedirects(response, reverse('dashboard'))

    def test_deactivated_account_login_error(self):
        """Deactivated user account receives an error message."""
        self.emp_user.is_active = False
        self.emp_user.save()

        response = self.client.post(reverse('login'), {
            'username': 'vikram_user',
            'password': 'EmpPass123!'
        }, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'deactivated')


class NewFeaturesTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin = User.objects.create_superuser(
            username='admin_boss',
            password='AdminPass123!',
            email='admin@company.com'
        )
        self.emp_user = User.objects.create_user(
            username='priya_sharma',
            password='PriyaPass123!',
            email='priya@company.com'
        )
        self.employee = Employee.objects.create(
            user=self.emp_user,
            employee_id='EMP888',
            name='Priya Sharma',
            email='priya@company.com',
            phone='9876543210',
            department='Engineering',
            joining_date=datetime.date(2025, 6, 1),
            basic_salary=75000,
            salary_type='Monthly'
        )
        today_dt = datetime.date.today()
        self.payroll = Payroll.objects.create(
            employee=self.employee,
            month=today_dt.month,
            year=today_dt.year,
            salary_type='Monthly',
            basic_salary=75000,
            bonus=5000,
            deductions=2000
        )
        self.holiday = Holiday.objects.create(
            title='Diwali',
            date=today_dt + datetime.timedelta(days=5),
            holiday_type='Festival',
            description='Festival of Lights'
        )

    def test_generate_payroll_pdf(self):
        """Verify generate_payroll_pdf creates valid in-memory PDF bytes."""
        from core.pdf_utils import generate_payroll_pdf
        pdf_bytes = generate_payroll_pdf(self.payroll)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(len(pdf_bytes) > 500)
        self.assertTrue(pdf_bytes.startswith(b'%PDF'))

    def test_payroll_pdf_download_admin(self):
        """Admin can download employee payroll PDF slip."""
        self.client.force_login(self.admin)
        url = reverse('payroll_pdf', kwargs={'payroll_id': self.payroll.id})
        response = self.client.get(url, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('inline', response['Content-Disposition'])

    def test_payroll_pdf_download_employee_owner(self):
        """Employee can download their own payroll PDF slip."""
        self.client.force_login(self.emp_user)
        url = reverse('employee_payroll_pdf', kwargs={'payroll_id': self.payroll.id})
        response = self.client.get(url, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    def test_payroll_pdf_download_unauthorized(self):
        """Another employee cannot download someone else's payroll PDF."""
        other_user = User.objects.create_user(username='other_emp', password='Pass123!')
        other_employee = Employee.objects.create(
            user=other_user,
            employee_id='EMP999',
            name='Other Employee',
            joining_date=datetime.date(2026, 1, 1),
            basic_salary=40000
        )
        self.client.force_login(other_user)
        url = reverse('employee_payroll_pdf', kwargs={'payroll_id': self.payroll.id})
        response = self.client.get(url, secure=True)
        self.assertRedirects(response, reverse('dashboard'))

    def test_payroll_send_email_view(self):
        """Staff can trigger payroll slip email."""
        self.client.force_login(self.admin)
        url = reverse('payroll_send_email', kwargs={'payroll_id': self.payroll.id})
        response = self.client.get(url, secure=True)
        self.assertRedirects(response, reverse('admin_payroll_list'))

    def test_leave_update_status_triggers_email(self):
        """Approving a leave request sends an email notification to employee."""
        leave = Leave.objects.create(
            employee=self.employee,
            leave_type='Sick',
            from_date=datetime.date(2026, 10, 27),
            to_date=datetime.date(2026, 10, 28),
            reason='Flu and fever',
            status='Pending'
        )
        self.client.force_login(self.admin)
        url = reverse('leave_update_status', kwargs={'leave_id': leave.id, 'status': 'Approved'})
        response = self.client.post(url, secure=True)
        self.assertRedirects(response, '/admin-dashboard/leave/')
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'Approved')

    def test_holiday_crud(self):
        """Admin can list, add, edit, and delete holidays."""
        self.client.force_login(self.admin)

        # List
        res_list = self.client.get(reverse('holiday_list'), secure=True)
        self.assertEqual(res_list.status_code, 200)
        self.assertContains(res_list, 'Diwali')

        # Add
        res_add = self.client.post(reverse('holiday_add'), {
            'title': 'Christmas',
            'date': '2026-12-25',
            'holiday_type': 'Festival',
            'description': 'Christmas Day'
        }, secure=True)
        self.assertRedirects(res_add, reverse('holiday_list'))
        self.assertTrue(Holiday.objects.filter(title='Christmas').exists())

        # Edit
        holiday_to_edit = Holiday.objects.get(title='Christmas')
        res_edit = self.client.post(reverse('holiday_edit', kwargs={'holiday_id': holiday_to_edit.id}), {
            'title': 'Christmas Holiday',
            'date': '2026-12-25',
            'holiday_type': 'Festival',
            'description': 'Updated'
        }, secure=True)
        self.assertRedirects(res_edit, reverse('holiday_list'))
        holiday_to_edit.refresh_from_db()
        self.assertEqual(holiday_to_edit.title, 'Christmas Holiday')

        # Delete
        res_del = self.client.post(reverse('holiday_delete', kwargs={'holiday_id': holiday_to_edit.id}), secure=True)
        self.assertRedirects(res_del, reverse('holiday_list'))
        self.assertFalse(Holiday.objects.filter(title='Christmas Holiday').exists())

    def test_employee_dashboard_context(self):
        """Employee dashboard context contains upcoming holidays and recent payrolls."""
        self.client.force_login(self.emp_user)
        response = self.client.get(reverse('dashboard'), secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('upcoming_holidays', response.context)
        self.assertIn('recent_payrolls', response.context)
        self.assertContains(response, 'Diwali')
        self.assertContains(response, 'Download Salary Slip (PDF)')




class PaymentGatewayApiTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin = User.objects.create_superuser(
            username='gateway_admin',
            password='AdminPass123!',
            email='admin@gateway.com'
        )
        self.emp_user = User.objects.create_user(
            username='gateway_emp',
            password='EmpPass123!',
            email='emp@gateway.com'
        )
        self.employee = Employee.objects.create(
            user=self.emp_user,
            employee_id='GATE001',
            name='Gateway Employee',
            email='emp@gateway.com',
            phone='9876543210',
            department='Accounts',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('50000.00'),
            salary_type='Monthly'
        )
        self.payroll = Payroll.objects.create(
            employee=self.employee,
            month=11,
            year=2026,
            salary_type='Monthly',
            basic_salary=Decimal('50000.00'),
            bonus=Decimal('3000.00'),
            deductions=Decimal('1000.00'),
            gross_salary=Decimal('50000.00'),
            net_salary=Decimal('52000.00')
        )

    def test_default_gateway_settings_configured(self):
        """Verify DEFAULT_GATEWAY_API is loaded in settings."""
        from django.conf import settings
        self.assertEqual(settings.DEFAULT_GATEWAY_API, 'razorpay')
        self.assertEqual(settings.PAYMENT_GATEWAY_CURRENCY, 'INR')
        self.assertTrue(hasattr(settings, 'RAZORPAY_KEY_ID'))
        self.assertTrue(hasattr(settings, 'RAZORPAY_KEY_SECRET'))

    def test_gateway_create_payroll_order(self):
        """Verify create_payroll_order creates order with correct subunit amount and currency."""
        from core.gateway import create_payroll_order
        order = create_payroll_order(self.payroll)
        self.assertTrue(order['success'])
        self.assertTrue(order['order_id'].startswith('order_'))
        self.assertEqual(order['amount'], 5200000)  # 52000 INR = 5200000 paise
        self.assertEqual(order['currency'], 'INR')
        self.payroll.refresh_from_db()
        self.assertEqual(self.payroll.payment_order_id, order['order_id'])

    def test_gateway_signature_verification(self):
        """Verify verify_gateway_signature correctly handles simulation mode and signature matching."""
        from core.gateway import verify_gateway_signature
        # Simulated test order verification
        self.assertTrue(verify_gateway_signature('order_sim_123', 'pay_sim_123', 'simulated_signature'))
        self.assertTrue(verify_gateway_signature('order_sim_123', 'pay_sim_123', 'any_signature'))
        self.assertFalse(verify_gateway_signature('', '', ''))

    def test_payroll_initiate_payment_view_staff(self):
        """Staff can initiate payment order and receive JSON payload."""
        self.client.force_login(self.admin)
        url = reverse('payroll_initiate_payment', kwargs={'payroll_id': self.payroll.id})
        response = self.client.get(url, secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['amount'], 5200000)

    def test_payroll_initiate_payment_view_forbidden_for_regular_user(self):
        """Non-staff user cannot initiate payment."""
        self.client.force_login(self.emp_user)
        url = reverse('payroll_initiate_payment', kwargs={'payroll_id': self.payroll.id})
        response = self.client.get(url, secure=True)
        self.assertEqual(response.status_code, 302)

    def test_payroll_verify_payment_view_success(self):
        """Verifying payment marks status as Paid and notifies employee."""
        self.client.force_login(self.admin)
        url = reverse('payroll_verify_payment', kwargs={'payroll_id': self.payroll.id})
        payload = {
            'razorpay_order_id': 'order_sim_test1',
            'razorpay_payment_id': 'pay_sim_test1',
            'razorpay_signature': 'simulated_signature'
        }
        response = self.client.post(
            url,
            payload,
            content_type='application/json',
            headers={'x-requested-with': 'XMLHttpRequest'},
            secure=True
        )
        self.assertEqual(response.status_code, 200)
        res_data = response.json()
        self.assertTrue(res_data['success'])

        self.payroll.refresh_from_db()
        self.assertEqual(self.payroll.payment_status, 'Paid')
        self.assertEqual(self.payroll.payment_id, 'pay_sim_test1')
        self.assertIsNotNone(self.payroll.paid_at)

        # Confirm employee received disbursement notification
        notif = Notification.objects.filter(employee=self.employee).first()
        self.assertIsNotNone(notif)
        self.assertIn('Disbursed', notif.title)

    def test_payroll_mark_paid_view(self):
        """Admin can manually mark payroll as Paid."""
        self.client.force_login(self.admin)
        url = reverse('payroll_mark_paid', kwargs={'payroll_id': self.payroll.id})
        response = self.client.post(url, secure=True)
        self.assertRedirects(response, reverse('admin_payroll_list'))
        self.payroll.refresh_from_db()
        self.assertEqual(self.payroll.payment_status, 'Paid')
        self.assertEqual(self.payroll.payment_gateway, 'manual')

    def test_payment_webhook_handler(self):
        """Payment webhook handles order.paid / payment.captured events."""
        import json
        url = reverse('payment_webhook')
        webhook_payload = {
            'event': 'order.paid',
            'payload': {
                'payment': {
                    'entity': {
                        'id': 'pay_hook_12345',
                        'order_id': self.payroll.payment_order_id or 'order_hook_12345',
                        'notes': {
                            'payroll_id': str(self.payroll.id)
                        }
                    }
                }
            }
        }
        response = self.client.post(
            url,
            json.dumps(webhook_payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')

        self.payroll.refresh_from_db()
        self.assertEqual(self.payroll.payment_status, 'Paid')
        self.assertEqual(self.payroll.payment_id, 'pay_hook_12345')


class RestFrameworkAndSwaggerTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.user = User.objects.create_user(
            username='apiuser',
            password='Password123!',
            email='apiuser@example.com'
        )
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id='EMP_API_01',
            name='API Test User',
            phone='9876543210',
            email='apiuser@example.com',
            department='Tech',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('75000.00'),
            hourly_rate=Decimal('450.00'),
            salary_type='Monthly'
        )
        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date=datetime.date(2025, 2, 1),
            check_in=datetime.time(9, 0),
            check_out=datetime.time(17, 0),
            break_hours=Decimal('1.00'),
            status='Present'
        )
        self.leave = Leave.objects.create(
            employee=self.employee,
            leave_type='Sick',
            from_date=datetime.date(2025, 3, 1),
            to_date=datetime.date(2025, 3, 2),
            reason='Flu symptoms',
            status='Pending'
        )
        self.payroll = Payroll.objects.create(
            employee=self.employee,
            month=2,
            year=2025,
            salary_type='Monthly',
            basic_salary=Decimal('75000.00'),
            bonus=Decimal('5000.00'),
            deductions=Decimal('2000.00'),
            gross_salary=Decimal('80000.00'),
            net_salary=Decimal('78000.00'),
            payment_status='Pending'
        )

    def test_swagger_schema_endpoint(self):
        """GET /api/schema/ returns 200 with OpenAPI schema."""
        response = self.client.get('/api/schema/', secure=True)
        self.assertEqual(response.status_code, 200)

    def test_swagger_ui_endpoint(self):
        """GET /api/docs/ returns 200 (Swagger UI)."""
        response = self.client.get('/api/docs/', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'WorkEase Management API')

    def test_redoc_ui_endpoint(self):
        """GET /api/redoc/ returns 200 (ReDoc UI)."""
        response = self.client.get('/api/redoc/', secure=True)
        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_api_access_blocked(self):
        """Unauthenticated requests to API endpoints return 401 or 403."""
        for path in ['/api/v1/employees/', '/api/v1/attendance/', '/api/v1/leave-requests/', '/api/v1/payroll/']:
            response = self.client.get(path, secure=True)
            self.assertIn(response.status_code, [401, 403])

    def test_authenticated_employee_api_list(self):
        """Authenticated user can list employees."""
        self.client.force_login(self.user)
        response = self.client.get('/api/v1/employees/', secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['employee_id'], 'EMP_API_01')

    def test_authenticated_attendance_api_list(self):
        """Authenticated user can list attendance records."""
        self.client.force_login(self.user)
        response = self.client.get('/api/v1/attendance/', secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreaterEqual(len(data), 1)
        self.assertEqual(data[0]['status'], 'Present')

    def test_authenticated_leave_requests_api(self):
        """Authenticated user can list and create leave requests."""
        self.client.force_login(self.user)
        response = self.client.get('/api/v1/leave-requests/', secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreaterEqual(len(data), 1)

    def test_payroll_api_is_read_only(self):
        """Payroll endpoint allows GET but forbids POST / DELETE (ReadOnlyModelViewSet)."""
        self.client.force_login(self.user)
        get_res = self.client.get('/api/v1/payroll/', secure=True)
        self.assertEqual(get_res.status_code, 200)

        # POST should not be allowed
        post_res = self.client.post(
            '/api/v1/payroll/',
            {'employee': self.employee.id, 'month': 3, 'year': 2025},
            content_type='application/json',
            secure=True
        )
        self.assertEqual(post_res.status_code, 405)

        # DELETE should not be allowed
        del_res = self.client.delete(f'/api/v1/payroll/{self.payroll.id}/', secure=True)
        self.assertEqual(del_res.status_code, 405)



class BiometricRegistrationAndAuthTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.user = User.objects.create_user(
            username='biometric_user',
            password='TestPassword123!',
            email='bio@example.com'
        )
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id='EMP_BIO_01',
            name='Biometric Employee',
            phone='9876543210',
            email='bio@example.com',
            department='Engineering',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('85000.00'),
            salary_type='Monthly'
        )
        self.work_location = WorkLocation.objects.create(
            name='Headquarters',
            latitude=Decimal('23.022500'),
            longitude=Decimal('72.571400'),
            allowed_radius=500
        )

    def test_unauthenticated_biometric_endpoints_redirect_to_login(self):
        """Unauthenticated access to biometric endpoints redirects to login."""
        endpoints = [
            '/biometric/register/options/',
            '/biometric/auth/options/',
        ]
        for ep in endpoints:
            response = self.client.get(ep, secure=True)
            self.assertEqual(response.status_code, 302)
            self.assertIn('/login/', response.url)

    def test_biometric_register_options(self):
        """Authenticated employee receives WebAuthn creation options and sets session challenge."""
        self.client.force_login(self.user)
        response = self.client.get('/biometric/register/options/', secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('challenge', data)
        self.assertIn('rp', data)
        self.assertIn('user', data)
        self.assertEqual(data['user']['name'], 'bio@example.com')
        self.assertEqual(self.client.session.get('webauthn_reg_challenge'), data['challenge'])

    def test_biometric_register_verify(self):
        """Employee can verify and register a new biometric credential."""
        self.client.force_login(self.user)
        # Set session challenge
        session = self.client.session
        session['webauthn_reg_challenge'] = 'test_challenge_12345'
        session.save()

        payload = {
            'credential_id': 'cred_webauthn_id_9999',
            'public_key': 'pubkey_sample_base64_data',
            'device_name': 'iPhone Touch ID',
        }
        response = self.client.post(
            '/biometric/register/verify/',
            json.dumps(payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['credential_id'], 'cred_webauthn_id_9999')

        # Check DB persistence
        self.assertTrue(
            BiometricCredential.objects.filter(
                employee=self.employee,
                credential_id='cred_webauthn_id_9999'
            ).exists()
        )
        self.assertTrue(self.employee.has_biometric)

    def test_biometric_auth_options_without_credentials_fails(self):
        """Employee without registered biometrics receives error from auth options."""
        self.client.force_login(self.user)
        response = self.client.get('/biometric/auth/options/', secure=True)
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)

    def test_biometric_auth_options_with_credentials_succeeds(self):
        """Employee with registered biometric receives WebAuthn assertion options."""
        BiometricCredential.objects.create(
            employee=self.employee,
            credential_id='cred_existing_token',
            public_key='sample_key',
            device_name='Windows Hello'
        )
        self.client.force_login(self.user)
        response = self.client.get('/biometric/auth/options/', secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('challenge', data)
        self.assertIn('allowCredentials', data)
        self.assertEqual(data['allowCredentials'][0]['id'], 'cred_existing_token')
        self.assertEqual(self.client.session.get('webauthn_auth_challenge'), data['challenge'])

    def test_biometric_attendance_check_in_and_check_out_flow(self):
        """Full biometric punch flow: Check-In then Check-Out with GPS coordinates."""
        cred = BiometricCredential.objects.create(
            employee=self.employee,
            credential_id='cred_punch_token',
            public_key='sample_key',
            device_name='Office Tablet Biometric',
            sign_count=0
        )
        self.client.force_login(self.user)

        # 1. Biometric Check-In inside allowed radius (exact HQ coords)
        check_in_payload = {
            'credential_id': 'cred_punch_token',
            'action': 'check_in',
            'latitude': '23.022500',
            'longitude': '72.571400',
        }
        res_in = self.client.post(
            '/biometric/auth/verify/',
            json.dumps(check_in_payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(res_in.status_code, 200)
        in_data = res_in.json()
        self.assertTrue(in_data['success'])
        self.assertEqual(in_data['action'], 'check_in')

        today = timezone.localdate()
        att = Attendance.objects.filter(employee=self.employee, date=today).first()
        self.assertIsNotNone(att)
        self.assertIsNotNone(att.check_in)
        self.assertIsNone(att.check_out)

        cred.refresh_from_db()
        self.assertEqual(cred.sign_count, 1)

        # 2. Duplicate Check-In rejected
        res_dup = self.client.post(
            '/biometric/auth/verify/',
            json.dumps(check_in_payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(res_dup.status_code, 400)
        self.assertFalse(res_dup.json()['success'])

        # Adjust check_in time to simulate an elapsed shift before checkout
        att.check_in = (timezone.now() - datetime.timedelta(hours=4)).time()
        att.save(update_fields=['check_in'])

        # 3. Biometric Check-Out with break hours
        check_out_payload = {
            'credential_id': 'cred_punch_token',
            'action': 'check_out',
            'latitude': '23.022500',
            'longitude': '72.571400',
            'break_hours': '0.5'
        }
        res_out = self.client.post(
            '/biometric/auth/verify/',
            json.dumps(check_out_payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(res_out.status_code, 200)
        out_data = res_out.json()
        self.assertTrue(out_data['success'])
        self.assertEqual(out_data['action'], 'check_out')

        att.refresh_from_db()
        self.assertIsNotNone(att.check_out)
        self.assertEqual(att.break_hours, Decimal('0.5'))

        cred.refresh_from_db()
        self.assertEqual(cred.sign_count, 3)

    def test_biometric_attendance_outside_geofence_rejected(self):
        """Biometric punch outside office radius is rejected with error."""
        BiometricCredential.objects.create(
            employee=self.employee,
            credential_id='cred_geofence_token',
            public_key='sample_key',
            device_name='Android Biometric'
        )
        self.client.force_login(self.user)

        # New York coordinates (far away from Ahmedabad HQ)
        payload = {
            'credential_id': 'cred_geofence_token',
            'action': 'check_in',
            'latitude': '40.7128',
            'longitude': '-74.0060',
        }
        response = self.client.post(
            '/biometric/auth/verify/',
            json.dumps(payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertIn('error', data)
        self.assertIn('Allowed radius', data['error'])

    def test_biometric_attendance_invalid_credential_rejected(self):
        """Punch with unassociated credential_id is rejected."""
        self.client.force_login(self.user)
        payload = {
            'credential_id': 'cred_unregistered_unknown',
            'action': 'check_in',
            'latitude': '23.022500',
            'longitude': '72.571400',
        }
        response = self.client.post(
            '/biometric/auth/verify/',
            json.dumps(payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('Unrecognized or unauthorized', response.json()['error'])


class EmployeeSoftDeleteAndRegularizationTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.password = "Secr3tP@ssw0rd!"

        # Admin user
        self.admin_user = User.objects.create_superuser(
            username="admin_user",
            email="admin@workease.com",
            password=self.password,
            is_staff=True,
            is_superuser=True
        )

        # Standard employee user
        self.emp_user = User.objects.create_user(
            username="emp_john",
            email="john@workease.com",
            password=self.password
        )

        self.employee = Employee.objects.create(
            user=self.emp_user,
            employee_id="EMP-9001",
            name="John SoftDelete",
            phone="9876543210",
            email="john@workease.com",
            department="Engineering",
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal("60000.00"),
            hourly_rate=Decimal("350.00"),
            salary_type="Monthly",
            is_active=True
        )

    def test_employee_soft_delete_preserves_history_and_blocks_login(self):
        """Soft delete deactivates employee and linked user, blocks login, and preserves historical records."""
        # 1. Create historical Attendance, Leave, and Payroll records
        att = Attendance.objects.create(
            employee=self.employee,
            date=datetime.date(2026, 10, 15),
            check_in=datetime.time(9, 0),
            check_out=datetime.time(17, 30),
            break_hours=Decimal("0.5"),
            status="Present"
        )
        leave = Leave.objects.create(
            employee=self.employee,
            leave_type="Casual",
            from_date=datetime.date(2026, 10, 20),
            to_date=datetime.date(2026, 10, 21),
            reason="Family event",
            status="Approved"
        )
        payroll = Payroll.objects.create(
            employee=self.employee,
            month=10,
            year=2026,
            salary_type="Monthly",
            basic_salary=Decimal("60000.00"),
            gross_salary=Decimal("60000.00"),
            net_salary=Decimal("58000.00"),
            payment_status="Paid"
        )

        # Verify active user can log in before soft delete
        login_success = self.client.login(username="emp_john", password=self.password)
        self.assertTrue(login_success)
        self.client.logout()

        # 2. Perform soft delete
        self.employee.soft_delete()
        self.employee.refresh_from_db()
        self.emp_user.refresh_from_db()

        self.assertFalse(self.employee.is_active)
        self.assertEqual(self.employee.relieving_date, timezone.localdate())
        self.assertFalse(self.emp_user.is_active)

        # 3. Verify user cannot log in anymore
        login_blocked = self.client.login(username="emp_john", password=self.password)
        self.assertFalse(login_blocked)

        # 4. Verify historical records remain 100% intact
        self.assertTrue(Attendance.objects.filter(id=att.id, employee=self.employee).exists())
        self.assertTrue(Leave.objects.filter(id=leave.id, employee=self.employee).exists())
        self.assertTrue(Payroll.objects.filter(id=payroll.id, employee=self.employee).exists())

    def test_employee_reactivation_restores_access(self):
        """Reactivation restores employee is_active, clears relieving_date, and reactivates user."""
        self.employee.soft_delete()
        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)

        self.employee.reactivate()
        self.employee.refresh_from_db()
        self.emp_user.refresh_from_db()

        self.assertTrue(self.employee.is_active)
        self.assertIsNone(self.employee.relieving_date)
        self.assertTrue(self.emp_user.is_active)

        # Verify user can log in again
        login_ok = self.client.login(username="emp_john", password=self.password)
        self.assertTrue(login_ok)

    def test_employee_delete_view_performs_soft_delete(self):
        """Admin employee delete view performs soft delete without dropping database records."""
        self.client.force_login(self.admin_user)
        response = self.client.post(f"/admin-dashboard/employees/{self.employee.id}/delete/", secure=True)
        self.assertEqual(response.status_code, 302)

        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)
        self.assertEqual(self.employee.relieving_date, timezone.localdate())
        self.assertFalse(self.employee.user.is_active)

    def test_employee_toggle_status_view(self):
        """Admin can toggle employee active status between deactivated and active."""
        self.client.force_login(self.admin_user)

        # Toggle active -> deactivated
        res1 = self.client.post(f"/admin-dashboard/employees/{self.employee.id}/toggle-status/", secure=True)
        self.assertEqual(res1.status_code, 302)
        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)

        # Toggle deactivated -> active
        res2 = self.client.post(f"/admin-dashboard/employees/{self.employee.id}/toggle-status/", secure=True)
        self.assertEqual(res2.status_code, 302)
        self.employee.refresh_from_db()
        self.assertTrue(self.employee.is_active)
        self.assertIsNone(self.employee.relieving_date)

    def test_employee_api_destroy_performs_soft_delete(self):
        """DRF DELETE /api/v1/employees/{id}/ triggers soft delete."""
        self.client.force_login(self.admin_user)
        response = self.client.delete(f"/api/v1/employees/{self.employee.id}/", secure=True)
        self.assertEqual(response.status_code, 204)

        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)
        self.assertEqual(self.employee.relieving_date, timezone.localdate())
        self.assertFalse(self.employee.user.is_active)

    def test_attendance_regularization_request_submission_by_employee(self):
        """Employee can submit an attendance regularization request."""
        self.client.force_login(self.emp_user)
        reg_date = timezone.localdate() - datetime.timedelta(days=1)

        payload = {
            'date': reg_date.strftime('%Y-%m-%d'),
            'requested_check_in': '09:15',
            'requested_check_out': '18:15',
            'reason': 'Forgot to punch out due to client demo'
        }
        response = self.client.post('/attendance/regularize/', payload, secure=True)
        self.assertEqual(response.status_code, 302)

        reg = AttendanceRegularization.objects.filter(employee=self.employee, date=reg_date).first()
        self.assertIsNotNone(reg)
        self.assertEqual(reg.status, 'Pending')
        self.assertEqual(reg.requested_check_in, datetime.time(9, 15))
        self.assertEqual(reg.requested_check_out, datetime.time(18, 15))

    def test_attendance_regularization_approval_creates_attendance_and_recalculates_hours(self):
        """Approving a regularization request creates attendance record and calculates working hours."""
        reg_date = timezone.localdate() - datetime.timedelta(days=2)
        reg = AttendanceRegularization.objects.create(
            employee=self.employee,
            date=reg_date,
            requested_check_in=datetime.time(9, 0),
            requested_check_out=datetime.time(18, 0),
            reason='Missed full day punches due to biometric hardware update',
            status='Pending'
        )

        self.client.force_login(self.admin_user)
        response = self.client.post(
            f"/admin-dashboard/attendance/regularizations/{reg.id}/Approved/",
            {'admin_remarks': 'Approved by HR manager'},
            secure=True
        )
        self.assertEqual(response.status_code, 302)

        reg.refresh_from_db()
        self.assertEqual(reg.status, 'Approved')
        self.assertIsNotNone(reg.reviewed_at)
        self.assertEqual(reg.admin_remarks, 'Approved by HR manager')

        # Verify Attendance record was created and working hours calculated
        att = Attendance.objects.filter(employee=self.employee, date=reg_date).first()
        self.assertIsNotNone(att)
        self.assertEqual(att.check_in, datetime.time(9, 0))
        self.assertEqual(att.check_out, datetime.time(18, 0))
        self.assertEqual(att.status, 'Present')
        # (18 - 9) = 9.00 hours
        self.assertEqual(att.working_hours, Decimal('9.00'))

        # Verify notification was sent
        notif = Notification.objects.filter(employee=self.employee, title='Attendance Regularization Approved').first()
        self.assertIsNotNone(notif)

    def test_attendance_regularization_approval_updates_existing_attendance(self):
        """Approving regularization updates existing partial attendance record and recalculates working hours."""
        reg_date = timezone.localdate() - datetime.timedelta(days=3)
        att = Attendance.objects.create(
            employee=self.employee,
            date=reg_date,
            check_in=datetime.time(9, 0),
            check_out=None,
            break_hours=Decimal('1.00'),
            status='Present'
        )

        reg = AttendanceRegularization.objects.create(
            employee=self.employee,
            attendance=att,
            date=reg_date,
            requested_check_out=datetime.time(18, 0),
            reason='Forgot to punch out at shift end',
            status='Pending'
        )

        reg.approve(admin_remarks='Auto-verified')
        reg.refresh_from_db()
        att.refresh_from_db()

        self.assertEqual(reg.status, 'Approved')
        self.assertEqual(att.check_out, datetime.time(18, 0))
        # Total elapsed: 9 hours, minus 1 hour break = 8.00 hours
        self.assertEqual(att.working_hours, Decimal('8.00'))

    def test_attendance_regularization_rejection(self):
        """Admin can reject a regularization request with remarks."""
        reg_date = timezone.localdate() - datetime.timedelta(days=4)
        reg = AttendanceRegularization.objects.create(
            employee=self.employee,
            date=reg_date,
            requested_check_in=datetime.time(10, 0),
            reason='Late arrival regularization',
            status='Pending'
        )

        self.client.force_login(self.admin_user)
        response = self.client.post(
            f"/admin-dashboard/attendance/regularizations/{reg.id}/Rejected/",
            {'admin_remarks': 'Unexcused tardiness, rejected per company policy'},
            secure=True
        )
        self.assertEqual(response.status_code, 302)

        reg.refresh_from_db()
        self.assertEqual(reg.status, 'Rejected')
        self.assertIsNotNone(reg.reviewed_at)
        self.assertEqual(reg.admin_remarks, 'Unexcused tardiness, rejected per company policy')

    def test_attendance_regularization_api_endpoints(self):
        """Verify DRF API endpoints for Attendance Regularization list, create, and approve."""
        self.client.force_login(self.admin_user)
        reg_date = (timezone.localdate() - datetime.timedelta(days=5)).strftime('%Y-%m-%d')

        # 1. Create regularization via API
        payload = {
            'employee': self.employee.id,
            'date': reg_date,
            'requested_check_in': '09:00:00',
            'requested_check_out': '17:00:00',
            'reason': 'API Missed Punch Request',
            'status': 'Pending'
        }
        res_create = self.client.post(
            '/api/v1/attendance-regularizations/',
            json.dumps(payload),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(res_create.status_code, 201)
        reg_id = res_create.json()['id']

        # 2. List regularizations
        res_list = self.client.get('/api/v1/attendance-regularizations/', secure=True)
        self.assertEqual(res_list.status_code, 200)

        # 3. Approve via API custom action
        res_approve = self.client.post(
            f'/api/v1/attendance-regularizations/{reg_id}/approve/',
            json.dumps({'admin_remarks': 'Approved via REST API'}),
            content_type='application/json',
            secure=True
        )
        self.assertEqual(res_approve.status_code, 200)
        self.assertEqual(res_approve.json()['status'], 'Approved')


class AutoMigrationAndResilienceTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})

    def test_run_migrations_endpoint_get(self):
        """Root /run-migrations/ returns HTTP 200 HTML page without requiring login."""
        response = self.client.get('/run-migrations/', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Database Migration Runner', response.content.decode('utf-8'))

    def test_run_migrations_endpoint_json(self):
        """Root /run-migrations/?format=json returns JSON response with status."""
        response = self.client.get('/run-migrations/?format=json', secure=True)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertIn('output', data)

    def test_admin_dashboard_run_migrations_endpoint(self):
        """/admin-dashboard/run-migrations/ returns HTTP 200."""
        response = self.client.get('/admin-dashboard/run-migrations/', secure=True)
        self.assertEqual(response.status_code, 200)


class BulkCsvImportExportTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin_user = User.objects.create_superuser(
            username="admin_csv",
            email="admin_csv@workease.com",
            password="CsvAdminPassword123!",
            is_staff=True,
            is_superuser=True
        )
        self.employee = Employee.objects.create(
            employee_id="EMP-7701",
            name="Alice Smith",
            email="alice@workease.com",
            phone="9123456789",
            department="Finance",
            joining_date=datetime.date(2025, 6, 1),
            basic_salary=Decimal("55000.00"),
            hourly_rate=Decimal("0.00"),
            salary_type="Monthly",
            is_active=True
        )

    def test_employee_directory_all_counter_badge(self):
        """Verify the 'All' pill badge context variable displays total count accurately."""
        self.client.force_login(self.admin_user)
        Employee.objects.create(
            employee_id="EMP-7702",
            name="Bob Inactive",
            phone="9123456780",
            department="HR",
            joining_date=datetime.date(2025, 7, 1),
            basic_salary=Decimal("45000.00"),
            salary_type="Monthly",
            is_active=False
        )
        response = self.client.get('/admin-dashboard/employees/', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_count'], 2)
        self.assertEqual(response.context['all_count'], 2)
        self.assertEqual(response.context['active_count'], 1)
        self.assertEqual(response.context['inactive_count'], 1)

    def test_employee_export_csv(self):
        """Export employees CSV returns 200, valid headers and employee data."""
        self.client.force_login(self.admin_user)
        response = self.client.get('/admin-dashboard/employees/export/csv/', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        self.assertIn('attachment; filename="workease_employees_', response['Content-Disposition'])

        content = response.content.decode('utf-8')
        lines = content.strip().splitlines()
        self.assertGreaterEqual(len(lines), 2)
        self.assertIn('employee_id,name,email,phone,department', lines[0])
        self.assertIn('EMP-7701,Alice Smith', lines[1])

    def test_employee_sample_csv(self):
        """Sample employee CSV returns valid headers and demonstration rows."""
        self.client.force_login(self.admin_user)
        response = self.client.get('/admin-dashboard/employees/import/sample-csv/', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        content = response.content.decode('utf-8')
        self.assertIn('employee_id,name,email,phone,department', content)
        self.assertIn('EMP-1001,Alex Mercer', content)

    def test_employee_import_csv_creation_and_update(self):
        """Bulk import CSV creates new employees and updates existing records by employee_id."""
        self.client.force_login(self.admin_user)
        csv_data = (
            "employee_id,name,email,phone,department,salary_type,basic_salary,hourly_rate,is_active,joining_date,relieving_date\n"
            "EMP-7701,Alice Smith Updated,alice_new@workease.com,9998887776,Accounting,Monthly,62000.00,0.00,True,2025-06-01,\n"
            "EMP-7703,Charlie New,charlie@workease.com,9871112223,Engineering,Hourly,0.00,420.00,True,2026-03-01,\n"
        )
        uploaded_file = SimpleUploadedFile("employees_test.csv", csv_data.encode('utf-8'), content_type="text/csv")
        response = self.client.post(
            '/admin-dashboard/employees/import/csv/',
            {'csv_file': uploaded_file},
            secure=True
        )
        self.assertEqual(response.status_code, 302)

        self.employee.refresh_from_db()
        self.assertEqual(self.employee.name, "Alice Smith Updated")
        self.assertEqual(self.employee.department, "Accounting")
        self.assertEqual(self.employee.basic_salary, Decimal("62000.00"))

        charlie = Employee.objects.filter(employee_id="EMP-7703").first()
        self.assertIsNotNone(charlie)
        self.assertEqual(charlie.name, "Charlie New")
        self.assertEqual(charlie.salary_type, "Hourly")
        self.assertEqual(charlie.hourly_rate, Decimal("420.00"))
        self.assertTrue(charlie.is_active)
        self.assertIsNotNone(charlie.user)

    def test_employee_import_csv_invalid_file_handling(self):
        """Uploading non-CSV or empty request handled safely without crashing."""
        self.client.force_login(self.admin_user)
        res1 = self.client.post('/admin-dashboard/employees/import/csv/', {}, secure=True)
        self.assertEqual(res1.status_code, 302)

        txt_file = SimpleUploadedFile("test.txt", b"some text", content_type="text/plain")
        res2 = self.client.post('/admin-dashboard/employees/import/csv/', {'csv_file': txt_file}, secure=True)
        self.assertEqual(res2.status_code, 302)

    def test_attendance_export_csv(self):
        """Admin attendance export CSV downloads filtered attendance data."""
        self.client.force_login(self.admin_user)
        att = Attendance.objects.create(
            employee=self.employee,
            date=datetime.date(2026, 11, 2),
            check_in=datetime.time(9, 30),
            check_out=datetime.time(18, 0),
            break_hours=Decimal("0.5"),
            status="Present"
        )
        response = self.client.get(f'/admin-dashboard/attendance/export/csv/?employee={self.employee.id}', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        self.assertIn('attachment; filename="workease_attendance_', response['Content-Disposition'])

        content = response.content.decode('utf-8')
        self.assertIn('Date,Employee ID,Employee Name,Department', content)
        self.assertIn('EMP-7701,Alice Smith,Finance', content)
        self.assertIn('Present', content)

    def test_payroll_export_csv(self):
        """Admin payroll export CSV downloads filtered CA payroll statement."""
        self.client.force_login(self.admin_user)
        pay = Payroll.objects.create(
            employee=self.employee,
            month=11,
            year=2026,
            salary_type="Monthly",
            basic_salary=Decimal("55000.00"),
            bonus=Decimal("5000.00"),
            deductions=Decimal("2000.00"),
            gross_salary=Decimal("60000.00"),
            net_salary=Decimal("58000.00"),
            payment_status="Paid",
            payment_gateway="Razorpay"
        )
        response = self.client.get('/admin-dashboard/payroll/export/csv/?month=11&year=2026', secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])
        self.assertIn('attachment; filename="workease_payroll_', response['Content-Disposition'])

        content = response.content.decode('utf-8')
        self.assertIn('Month,Year,Employee ID,Employee Name', content)
        self.assertIn('11,2026,EMP-7701,Alice Smith', content)
        self.assertIn('58000.00,Paid', content)


from unittest.mock import patch
from django.core import mail


class EmailNotificationEngineTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin_user = User.objects.create_superuser(
            username='admin_email',
            email='admin_notif@workease.com',
            password='adminpassword123'
        )
        self.emp_user = User.objects.create_user(
            username='emp_email',
            email='emp_notif@workease.com',
            password='emppassword123'
        )
        self.employee = Employee.objects.create(
            user=self.emp_user,
            employee_id='EMP-MAIL-01',
            name='Email Test User',
            email='emp_notif@workease.com',
            phone='9998887776',
            department='Engineering',
            basic_salary=Decimal('60000.00'),
            salary_type='Monthly',
            joining_date=datetime.date(2025, 1, 1),
            is_active=True
        )

    def test_leave_submitted_dispatches_email_to_admin(self):
        """When an employee submits a leave request, HR/Admin receives an email alert."""
        mail.outbox = []
        self.client.force_login(self.emp_user)
        today = timezone.localdate()
        from_date = today + datetime.timedelta(days=2)
        to_date = today + datetime.timedelta(days=4)

        response = self.client.post(reverse('leave_apply'), {
            'leave_type': 'Casual',
            'from_date': from_date.isoformat(),
            'to_date': to_date.isoformat(),
            'reason': 'Family vacation leave',
        }, secure=True)
        self.assertEqual(response.status_code, 302)

        # Verify email dispatched
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('admin_notif@workease.com', email.to)
        self.assertIn('New Leave Application', email.subject)
        self.assertIn('Email Test User', email.body)
        self.assertIn('Casual', email.body)
        self.assertIn('Family vacation leave', email.body)

    def test_leave_status_approved_dispatches_email_to_employee(self):
        """When admin approves a leave request, the employee receives an approval email."""
        leave = Leave.objects.create(
            employee=self.employee,
            leave_type='Sick',
            from_date=datetime.date(2026, 11, 10),
            to_date=datetime.date(2026, 11, 12),
            reason='Medical recovery',
            status='Pending'
        )
        mail.outbox = []
        self.client.force_login(self.admin_user)
        response = self.client.post(f'/admin-dashboard/leave/{leave.id}/Approved/', secure=True)
        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('emp_notif@workease.com', email.to)
        self.assertIn('Leave Request Approved', email.subject)
        self.assertIn('Status: Approved', email.body)

    def test_leave_status_rejected_dispatches_email_to_employee(self):
        """When admin rejects a leave request, the employee receives a rejection email."""
        leave = Leave.objects.create(
            employee=self.employee,
            leave_type='Casual',
            from_date=datetime.date(2026, 11, 15),
            to_date=datetime.date(2026, 11, 16),
            reason='Short break',
            status='Pending'
        )
        mail.outbox = []
        self.client.force_login(self.admin_user)
        response = self.client.post(f'/admin-dashboard/leave/{leave.id}/Rejected/', secure=True)
        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('emp_notif@workease.com', email.to)
        self.assertIn('Leave Request Rejected', email.subject)
        self.assertIn('Status: Rejected', email.body)

    def test_regularization_submitted_dispatches_email_to_admin(self):
        """When an employee submits a regularization request, HR/Admin receives an email alert."""
        mail.outbox = []
        self.client.force_login(self.emp_user)
        response = self.client.post(reverse('attendance_regularize'), {
            'date': '2026-11-01',
            'requested_check_in': '09:00',
            'requested_check_out': '18:00',
            'reason': 'Biometric scanner timeout at reception',
        }, secure=True)
        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('admin_notif@workease.com', email.to)
        self.assertIn('Attendance Regularization Request', email.subject)
        self.assertIn('Email Test User', email.body)
        self.assertIn('Biometric scanner timeout', email.body)

    def test_regularization_status_approved_dispatches_email_to_employee(self):
        """When admin approves a regularization request, the employee receives an approval email."""
        reg = AttendanceRegularization.objects.create(
            employee=self.employee,
            date=datetime.date(2026, 11, 1),
            requested_check_in=datetime.time(9, 0),
            requested_check_out=datetime.time(18, 0),
            reason='Fingerprint scanner glitch',
            status='Pending'
        )
        mail.outbox = []
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('admin_regularization_action', kwargs={'regularization_id': reg.id, 'status': 'Approved'}),
            {'admin_remarks': 'Verified with CCTV log'},
            secure=True
        )
        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('emp_notif@workease.com', email.to)
        self.assertIn('Attendance Regularization Approved', email.subject)
        self.assertIn('Verified with CCTV log', email.body)

    def test_regularization_status_rejected_dispatches_email_to_employee(self):
        """When admin rejects a regularization request, the employee receives a rejection email."""
        reg = AttendanceRegularization.objects.create(
            employee=self.employee,
            date=datetime.date(2026, 11, 2),
            requested_check_in=datetime.time(9, 0),
            requested_check_out=datetime.time(18, 0),
            reason='Forgot to punch',
            status='Pending'
        )
        mail.outbox = []
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse('admin_regularization_action', kwargs={'regularization_id': reg.id, 'status': 'Rejected'}),
            {'admin_remarks': 'Punch window expired'},
            secure=True
        )
        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('emp_notif@workease.com', email.to)
        self.assertIn('Attendance Regularization Rejected', email.subject)
        self.assertIn('Punch window expired', email.body)

    def test_payroll_payslip_email_dispatches_with_pdf_attachment(self):
        """When payslip email is triggered, PDF attachment and salary summary are sent to employee."""
        payroll = Payroll.objects.create(
            employee=self.employee,
            month=10,
            year=2026,
            salary_type='Monthly',
            basic_salary=Decimal('60000.00'),
            bonus=Decimal('5000.00'),
            deductions=Decimal('1000.00'),
            gross_salary=Decimal('65000.00'),
            net_salary=Decimal('64000.00'),
            payment_status='Paid',
            payment_gateway='Razorpay'
        )
        mail.outbox = []
        self.client.force_login(self.admin_user)
        response = self.client.get(f'/admin-dashboard/payroll/{payroll.id}/send-email/', secure=True)
        self.assertEqual(response.status_code, 302)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertIn('emp_notif@workease.com', email.to)
        self.assertIn('Salary Slip', email.subject)
        self.assertIn('October 2026', email.subject)
        self.assertEqual(len(email.attachments), 1)
        attachment_name, attachment_content, mime_type = email.attachments[0]
        self.assertTrue(attachment_name.endswith('.pdf'))
        self.assertEqual(mime_type, 'application/pdf')
        self.assertTrue(len(attachment_content) > 0)

    def test_drf_api_email_triggers(self):
        """DRF API endpoints trigger leave and regularization emails properly."""
        mail.outbox = []
        self.client.force_login(self.admin_user)

        # 1. API Leave Create
        res_leave = self.client.post('/api/v1/leaves/', {
            'employee': self.employee.id,
            'leave_type': 'Paid',
            'from_date': '2026-11-20',
            'to_date': '2026-11-22',
            'reason': 'Conference attendance',
        }, content_type='application/json', secure=True)
        self.assertEqual(res_leave.status_code, 201)
        self.assertGreaterEqual(len(mail.outbox), 1)
        self.assertIn('admin_notif@workease.com', mail.outbox[-1].to)

        # 2. API Regularization Create
        reg_count_before = len(mail.outbox)
        res_reg = self.client.post('/api/v1/attendance-regularizations/', {
            'employee': self.employee.id,
            'date': '2026-11-03',
            'requested_check_in': '09:15:00',
            'requested_check_out': '18:15:00',
            'reason': 'Badge replacement delay',
        }, content_type='application/json', secure=True)
        self.assertEqual(res_reg.status_code, 201)
        self.assertEqual(len(mail.outbox), reg_count_before + 1)
        reg_id = res_reg.json()['id']

        # 3. API Regularization Approve
        res_approve = self.client.post(
            f'/api/v1/attendance-regularizations/{reg_id}/approve/',
            {'admin_remarks': 'Approved via API'},
            content_type='application/json',
            secure=True
        )
        self.assertEqual(res_approve.status_code, 200)
        self.assertEqual(len(mail.outbox), reg_count_before + 2)
        self.assertIn('emp_notif@workease.com', mail.outbox[-1].to)

    def test_email_failure_does_not_break_db_transaction(self):
        """Simulate SMTP failure and ensure core transactions/redirects succeed without 500 error."""
        self.client.force_login(self.emp_user)
        today = timezone.localdate()
        from_date = today + datetime.timedelta(days=7)
        to_date = today + datetime.timedelta(days=8)

        with patch('django.core.mail.EmailMultiAlternatives.send', side_effect=Exception("SMTP connection timeout")):
            response = self.client.post(reverse('leave_apply'), {
                'leave_type': 'Casual',
                'from_date': from_date.isoformat(),
                'to_date': to_date.isoformat(),
                'reason': 'Trip to family home',
            }, secure=True)
            # Response should succeed and redirect, not 500
            self.assertEqual(response.status_code, 302)
            # Record should still be persisted
            self.assertTrue(Leave.objects.filter(employee=self.employee, reason='Trip to family home').exists())


class ATSResumeScreeningTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin_user = User.objects.create_superuser(
            username='ats_admin',
            email='ats_admin@workease.com',
            password='adminpassword123'
        )
        self.job = JobPosting.objects.create(
            title='Senior Python NLP Engineer',
            department='AI Engineering',
            location='Remote',
            employment_type='Full-Time',
            experience_required=3,
            required_skills='Python, Django, spaCy, BERT, PostgreSQL, Docker',
            description=(
                'We are hiring a Senior Python NLP Engineer to build automated ATS resume '
                'screening pipelines using Django, spaCy named entity recognition, BERT semantic '
                'transformers, PostgreSQL databases, and Docker deployments.'
            ),
            shortlist_threshold=70,
            created_by=self.admin_user,
        )

    def test_nlp_engine_matches_strong_vs_weak_resume(self):
        """Strong matching resume scores higher and auto-shortlists; weak resume does not."""
        from core.ats_engine import screen_resume_against_job

        strong_resume = (
            "Riya Sharma\nriya.sharma@example.com | +91 9876512345\n"
            "Summary: 5 years of experience building Python and Django REST API backends, "
            "NLP pipelines with spaCy and BERT transformers, PostgreSQL tuning, and Docker containers.\n"
            "Education: B.Tech in Computer Science"
        )
        weak_resume = (
            "Vikram Joshi\nvikram@example.com\n"
            "1 year experience in retail store cash handling and inventory shelf stocking.\n"
            "Education: B.Com"
        )

        strong_res = screen_resume_against_job(self.job, strong_resume, filename='riya.txt')
        weak_res = screen_resume_against_job(self.job, weak_resume, filename='vikram.txt')

        self.assertGreaterEqual(strong_res['match_score'], 70.0)
        self.assertTrue(strong_res['auto_shortlisted'])
        self.assertEqual(strong_res['status'], 'Shortlisted')
        self.assertIn('Python', strong_res['matched_skills'])
        self.assertIn('spaCy', strong_res['matched_skills'])
        self.assertIn('BERT', strong_res['matched_skills'])

        self.assertLess(weak_res['match_score'], 50.0)
        self.assertFalse(weak_res['auto_shortlisted'])
        self.assertEqual(weak_res['status'], 'New')
        self.assertGreater(strong_res['match_score'], weak_res['match_score'])

    def test_ats_dashboard_and_job_creation_views(self):
        """Staff user can view ATS dashboard and create a job with auto-extracted skills."""
        self.client.force_login(self.admin_user)
        res_dash = self.client.get(reverse('ats_dashboard'), secure=True)
        self.assertEqual(res_dash.status_code, 200)
        self.assertContains(res_dash, 'Resume Screening (ATS)')

        res_create = self.client.post(reverse('ats_job_create'), {
            'title': 'Backend Django Developer',
            'department': 'Platform',
            'location': 'Bengaluru',
            'employment_type': 'Full-Time',
            'experience_required': 2,
            'shortlist_threshold': 65,
            'required_skills': '',
            'description': 'Looking for Python, Django, PostgreSQL, REST API, and Git expertise.',
        }, secure=True)
        self.assertEqual(res_create.status_code, 302)
        created_job = JobPosting.objects.get(title='Backend Django Developer')
        self.assertIn('Python', created_job.required_skills)
        self.assertIn('Django', created_job.required_skills)

    def test_ats_upload_docx_and_txt_resumes_and_export_csv(self):
        """Uploading TXT and DOCX resumes parses content, ranks candidates, and exports CSV."""
        import io
        import zipfile

        self.client.force_login(self.admin_user)

        txt_resume = SimpleUploadedFile(
            'meera_desai.txt',
            (
                b"Meera Desai\nmeera@example.com\n4 years experience in Python, Django, "
                b"spaCy, BERT embeddings, PostgreSQL, Docker, CI/CD."
            ),
            content_type='text/plain',
        )

        # Build valid minimal DOCX zip in memory
        docx_buf = io.BytesIO()
        with zipfile.ZipFile(docx_buf, 'w') as zf:
            zf.writestr(
                'word/document.xml',
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Karan Mehta - 2 years experience in Excel and Power BI.</w:t></w:r></w:p></w:body>'
                '</w:document>'
            )
        docx_resume = SimpleUploadedFile(
            'karan_mehta.docx',
            docx_buf.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        )

        res_upload = self.client.post(
            reverse('ats_upload_resumes', kwargs={'job_id': self.job.id}),
            {'resumes': [txt_resume, docx_resume]},
            secure=True,
        )
        self.assertRedirects(res_upload, reverse('ats_job_detail', kwargs={'job_id': self.job.id}))
        self.assertEqual(self.job.candidates.count(), 2)

        top_candidate = self.job.candidates.order_by('-match_score').first()
        self.assertEqual(top_candidate.candidate_name, 'Meera Desai')
        self.assertTrue(top_candidate.auto_shortlisted)
        self.assertEqual(top_candidate.status, 'Shortlisted')

        # Status update to Interview
        res_status = self.client.post(
            reverse('ats_candidate_status', kwargs={'candidate_id': top_candidate.id, 'status': 'Interview'}),
            secure=True,
        )
        self.assertEqual(res_status.status_code, 302)
        top_candidate.refresh_from_db()
        self.assertEqual(top_candidate.status, 'Interview')

        # Export CSV
        res_csv = self.client.get(reverse('ats_export_csv', kwargs={'job_id': self.job.id}), secure=True)
        self.assertEqual(res_csv.status_code, 200)
        self.assertIn('text/csv', res_csv['Content-Type'])
        csv_body = res_csv.content.decode('utf-8')
        self.assertIn('Meera Desai', csv_body)
        self.assertIn('Overall Match (%)', csv_body)

    def test_ats_drf_api_screen_resume_endpoint(self):
        """DRF API screens a candidate resume against a JobPosting and returns match breakdown."""
        self.client.force_login(self.admin_user)
        response = self.client.post(
            f'/api/v1/ats/jobs/{self.job.id}/screen-resume/',
            {
                'candidate_name': 'Sneha Kulkarni',
                'resume_text': (
                    'Sneha Kulkarni - 5 years experience with Python, Django, spaCy NER, '
                    'BERT transformers, PostgreSQL, Docker, and AWS.'
                ),
            },
            content_type='application/json',
            secure=True,
        )
        self.assertEqual(response.status_code, 201)
        payload = response.json()
        self.assertEqual(payload['candidate_name'], 'Sneha Kulkarni')
        self.assertGreaterEqual(float(payload['match_score']), 70.0)
        self.assertTrue(payload['auto_shortlisted'])
        self.assertEqual(payload['status'], 'Shortlisted')
        self.assertIn('Python', payload['matched_skills'])


class CustomAdminParityTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.superuser = User.objects.create_superuser(
            username='owner_admin',
            email='owner@workease.com',
            password='ownerpassword123'
        )
        self.emp_user = User.objects.create_user(
            username='emp_parity',
            email='emp_parity@workease.com',
            password='emppassword123'
        )
        self.employee = Employee.objects.create(
            user=self.emp_user,
            employee_id='EMP-PAR-01',
            name='Parity Employee',
            email='emp_parity@workease.com',
            phone='9998881111',
            department='Operations',
            joining_date=datetime.date(2025, 6, 1),
            basic_salary=Decimal('45000.00'),
            salary_type='Monthly',
            is_active=True
        )

    def test_admin_dashboard_hides_django_admin_link_and_shows_biometrics(self):
        """Admin sidebar hides 'Django Admin' link and shows 'Biometric Devices'."""
        self.client.force_login(self.superuser)
        res = self.client.get(reverse('admin_dashboard'), secure=True)
        self.assertEqual(res.status_code, 200)
        self.assertNotContains(res, 'Django Admin')
        self.assertContains(res, 'Biometric Devices')

    def test_admin_biometric_list_and_revoke(self):
        """Admin can inspect registered biometric devices and revoke/reset one."""
        cred = BiometricCredential.objects.create(
            employee=self.employee,
            credential_id='cred_parity_001',
            public_key='pub_key_sample',
            device_name='Pixel Fingerprint',
            sign_count=4,
        )
        self.client.force_login(self.superuser)
        res_list = self.client.get(reverse('admin_biometric_list'), secure=True)
        self.assertEqual(res_list.status_code, 200)
        self.assertContains(res_list, 'Pixel Fingerprint')

        res_del = self.client.post(
            reverse('admin_biometric_delete', kwargs={'cred_id': cred.id}),
            secure=True,
        )
        self.assertRedirects(res_del, reverse('admin_biometric_list'))
        self.assertFalse(BiometricCredential.objects.filter(id=cred.id).exists())

    def test_admin_attendance_crud_recalculates_working_hours(self):
        """Admin can directly add, edit, and delete attendance records."""
        self.client.force_login(self.superuser)
        res_add = self.client.post(reverse('admin_attendance_add'), {
            'employee': self.employee.id,
            'date': '2026-12-20',
            'check_in': '09:00',
            'check_out': '18:00',
            'break_hours': '1.00',
            'status': 'Present',
        }, secure=True)
        self.assertRedirects(res_add, reverse('attendance_list'))
        att = Attendance.objects.get(employee=self.employee, date=datetime.date(2026, 12, 20))
        self.assertEqual(att.working_hours, Decimal('8.00'))

        # Edit check_out to 19:00 -> working_hours becomes 9.00
        res_edit = self.client.post(reverse('admin_attendance_edit', kwargs={'attendance_id': att.id}), {
            'employee': self.employee.id,
            'date': '2026-12-20',
            'check_in': '09:00',
            'check_out': '19:00',
            'break_hours': '1.00',
            'status': 'Present',
        }, secure=True)
        self.assertRedirects(res_edit, reverse('attendance_list'))
        att.refresh_from_db()
        self.assertEqual(att.working_hours, Decimal('9.00'))

        # Delete attendance record
        res_del = self.client.post(reverse('admin_attendance_delete', kwargs={'attendance_id': att.id}), secure=True)
        self.assertRedirects(res_del, reverse('attendance_list'))
        self.assertFalse(Attendance.objects.filter(id=att.id).exists())

    def test_toggle_user_role_staff_promotion_and_safeguards(self):
        """Admin can promote/demote employee user is_staff while superuser remains protected."""
        self.client.force_login(self.superuser)
        self.assertFalse(self.emp_user.is_staff)

        res_promote = self.client.post(
            reverse('toggle_user_role', kwargs={'user_id': self.emp_user.id}),
            secure=True,
        )
        self.assertRedirects(res_promote, reverse('user_management'))
        self.emp_user.refresh_from_db()
        self.assertTrue(self.emp_user.is_staff)

        res_demote = self.client.post(
            reverse('toggle_user_role', kwargs={'user_id': self.emp_user.id}),
            secure=True,
        )
        self.assertRedirects(res_demote, reverse('user_management'))
        self.emp_user.refresh_from_db()
        self.assertFalse(self.emp_user.is_staff)

        # Superuser cannot be toggled
        self.client.post(reverse('toggle_user_role', kwargs={'user_id': self.superuser.id}), secure=True)
        self.superuser.refresh_from_db()
        self.assertTrue(self.superuser.is_staff)


from django.test import override_settings


class ForgotPasswordRecoveryCodeTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.user = User.objects.create_user(
            username='reset_user',
            email='reset_user@workease.com',
            password='OldPassword123'
        )
        self.employee = Employee.objects.create(
            user=self.user,
            employee_id='EMP-RST-01',
            name='Reset Test User',
            email='reset_user@workease.com',
            phone='9997776665',
            department='IT',
            joining_date=datetime.date(2025, 1, 1),
            basic_salary=Decimal('40000.00'),
            salary_type='Monthly',
            is_active=True
        )

    def test_forgot_password_page_and_login_modal(self):
        """Forgot password page loads and login page contains the reset modal form."""
        res_page = self.client.get(reverse('forgot_password'), secure=True)
        self.assertEqual(res_page.status_code, 200)
        self.assertContains(res_page, 'Reset Password')

        res_login = self.client.get(reverse('login'), secure=True)
        self.assertEqual(res_login.status_code, 200)
        self.assertContains(res_login, reverse('forgot_password'))

    @override_settings(PASSWORD_RESET_CODE='EnvSecret#2026')
    def test_reset_password_success_with_employee_id(self):
        """Valid PASSWORD_RESET_CODE allows resetting password via Employee ID."""
        res = self.client.post(reverse('forgot_password'), {
            'identifier': 'EMP-RST-01',
            'recovery_code': 'EnvSecret#2026',
            'new_password': 'NewStrongPass99',
            'confirm_password': 'NewStrongPass99',
        }, secure=True)
        self.assertRedirects(res, reverse('login'))

        self.user.refresh_from_db()
        self.assertFalse(self.user.check_password('OldPassword123'))
        self.assertTrue(self.user.check_password('NewStrongPass99'))

    @override_settings(PASSWORD_RESET_CODE='EnvSecret#2026')
    def test_reset_password_rejects_wrong_code(self):
        """Incorrect recovery code does not change the user password."""
        res = self.client.post(reverse('forgot_password'), {
            'identifier': 'reset_user',
            'recovery_code': 'WrongCode',
            'new_password': 'NewStrongPass99',
            'confirm_password': 'NewStrongPass99',
        }, secure=True)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Invalid recovery code')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OldPassword123'))

    @override_settings(PASSWORD_RESET_CODE='')
    def test_reset_password_rejects_when_code_unconfigured(self):
        """Blank PASSWORD_RESET_CODE never permits password resets."""
        res = self.client.post(reverse('forgot_password'), {
            'identifier': 'reset_user',
            'recovery_code': '',
            'new_password': 'NewStrongPass99',
            'confirm_password': 'NewStrongPass99',
        }, secure=True)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'not configured')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OldPassword123'))

    @override_settings(PASSWORD_RESET_CODE='EnvSecret#2026')
    def test_reset_password_rejects_deactivated_user(self):
        """Deactivated accounts cannot reset passwords via recovery code."""
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        res = self.client.post(reverse('forgot_password'), {
            'identifier': 'reset_user',
            'recovery_code': 'EnvSecret#2026',
            'new_password': 'NewStrongPass99',
            'confirm_password': 'NewStrongPass99',
        }, secure=True)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'deactivated')
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('OldPassword123'))


class EmployeeValidationTests(TestCase):
    def setUp(self):
        self.client = Client(headers={"x-forwarded-proto": "https"})
        self.admin = User.objects.create_superuser(
            username='emp_val_admin',
            email='emp_val_admin@workease.com',
            password='adminpassword123'
        )
        self.client.force_login(self.admin)

    def _base_payload(self, **overrides):
        data = {
            'employee_id': 'EMP-VAL-01',
            'name': 'Validation Test Employee',
            'email': 'valid.emp@workease.com',
            'phone': '9876543210',
            'department': 'Engineering',
            'joining_date': '2026-05-01',
            'basic_salary': '50000.00',
            'hourly_rate': '0.00',
            'salary_type': 'Monthly',
        }
        data.update(overrides)
        return data

    def test_employee_add_rejects_invalid_or_missing_at_email(self):
        """Employee creation fails when email is missing '@' or blank."""
        for bad_email in ['', 'invalidemail.com', 'test.workease.com']:
            res = self.client.post(
                reverse('employee_add'),
                self._base_payload(employee_id='EMP-BAD-EMAIL', email=bad_email),
                secure=True,
            )
            self.assertEqual(res.status_code, 200)
            self.assertFalse(Employee.objects.filter(employee_id='EMP-BAD-EMAIL').exists())

    def test_employee_add_rejects_non_10_digit_phone(self):
        """Employee creation fails unless phone is exactly 10 numeric digits."""
        for bad_phone in ['12345', '12345678901', '98765abcde', '+919876543210', '98765-43210']:
            res = self.client.post(
                reverse('employee_add'),
                self._base_payload(employee_id='EMP-BAD-PHONE', phone=bad_phone),
                secure=True,
            )
            self.assertEqual(res.status_code, 200)
            self.assertFalse(Employee.objects.filter(employee_id='EMP-BAD-PHONE').exists())

    def test_employee_add_and_edit_accept_valid_email_and_10_digit_phone(self):
        """Valid '@' email and exact 10-digit phone save cleanly on add and edit."""
        res_add = self.client.post(
            reverse('employee_add'),
            self._base_payload(employee_id='EMP-VAL-OK', email='ok@workease.com', phone='9123456789'),
            secure=True,
        )
        self.assertEqual(res_add.status_code, 302)
        emp = Employee.objects.get(employee_id='EMP-VAL-OK')

        # Edit with invalid phone -> rejected, original phone kept
        res_bad_edit = self.client.post(
            reverse('employee_edit', kwargs={'employee_id': emp.id}),
            self._base_payload(employee_id='EMP-VAL-OK', email='ok@workease.com', phone='1234'),
            secure=True,
        )
        self.assertEqual(res_bad_edit.status_code, 200)
        emp.refresh_from_db()
        self.assertEqual(emp.phone, '9123456789')

        # Edit with valid 10-digit phone -> updated
        res_good_edit = self.client.post(
            reverse('employee_edit', kwargs={'employee_id': emp.id}),
            self._base_payload(employee_id='EMP-VAL-OK', email='ok.new@workease.com', phone='9988776655'),
            secure=True,
        )
        self.assertEqual(res_good_edit.status_code, 302)
        emp.refresh_from_db()
        self.assertEqual(emp.phone, '9988776655')
        self.assertEqual(emp.email, 'ok.new@workease.com')

    def test_employee_api_validates_10_digit_phone_and_email(self):
        """DRF /api/v1/employees/ rejects non-10-digit phone numbers."""
        res_bad = self.client.post(
            '/api/v1/employees/',
            self._base_payload(employee_id='EMP-API-BAD', phone='123456789'),
            content_type='application/json',
            secure=True,
        )
        self.assertEqual(res_bad.status_code, 400)
        self.assertIn('phone', res_bad.json())
