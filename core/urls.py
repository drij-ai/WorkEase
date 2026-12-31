from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/employees/', views.employee_list, name='employee_list'),
    path('admin-dashboard/users/', views.user_management, name='user_management'),
    path('admin-dashboard/users/add/', views.user_add, name='user_add'),
    path('profile/', views.employee_profile, name='employee_profile'),
    
    path(
        'notifications/',
        views.employee_notifications,
        name='employee_notifications'
    ),
    path(
        'notifications/<int:notification_id>/read/',
        views.mark_notification_read,
        name='mark_notification_read'
    ),

    path(
        'admin-dashboard/users/<int:user_id>/toggle-status/',
        views.toggle_user_status,
        name='toggle_user_status'
    ),

    path(
        'admin-dashboard/users/<int:user_id>/toggle-role/',
        views.toggle_user_role,
        name='toggle_user_role'
    ),

    path(
        'admin-dashboard/users/<int:user_id>/reset-password/',
        views.reset_user_password,
        name='reset_user_password'
    ),

    path(
        'admin-dashboard/attendance/',
        views.attendance_list,
        name='attendance_list'
    ),
    path(
        'admin-dashboard/attendance/add/',
        views.admin_attendance_add,
        name='admin_attendance_add'
    ),
    path(
        'admin-dashboard/attendance/<int:attendance_id>/edit/',
        views.admin_attendance_edit,
        name='admin_attendance_edit'
    ),
    path(
        'admin-dashboard/attendance/<int:attendance_id>/delete/',
        views.admin_attendance_delete,
        name='admin_attendance_delete'
    ),

    path(
        'admin-dashboard/leave/',
        views.admin_leave_list,
        name='admin_leave_list'
    ),

    path(
        'admin-dashboard/payroll/',
        views.admin_payroll_list,
        name='admin_payroll_list'
    ),

    path(
        'admin-dashboard/payroll/add/',
        views.payroll_add,
        name='payroll_add'
    ),

    path(
        'admin-dashboard/payroll/<int:payroll_id>/edit/',
        views.payroll_edit,
        name='payroll_edit'
    ),

    path(
        'admin-dashboard/payroll/<int:payroll_id>/delete/',
        views.payroll_delete,
        name='payroll_delete'
    ),
    path(
        'admin-dashboard/payroll/<int:payroll_id>/pdf/',
        views.payroll_pdf_download,
        name='payroll_pdf'
    ),
    path(
        'admin-dashboard/payroll/<int:payroll_id>/send-email/',
        views.payroll_send_email,
        name='payroll_send_email'
    ),
    # Payment Gateway API Endpoints
    path(
        'admin-dashboard/payroll/<int:payroll_id>/initiate-payment/',
        views.payroll_initiate_payment,
        name='payroll_initiate_payment'
    ),
    path(
        'admin-dashboard/payroll/<int:payroll_id>/verify-payment/',
        views.payroll_verify_payment,
        name='payroll_verify_payment'
    ),
    path(
        'admin-dashboard/payroll/<int:payroll_id>/mark-paid/',
        views.payroll_mark_paid,
        name='payroll_mark_paid'
    ),
    path(
        'api/payment/webhook/',
        views.payment_webhook,
        name='payment_webhook'
    ),
    path(
        'my-payroll/<int:payroll_id>/pdf/',
        views.payroll_pdf_download,
        name='employee_payroll_pdf'
    ),
    path(
        'admin-dashboard/holidays/',
        views.holiday_list,
        name='holiday_list'
    ),
    path(
        'admin-dashboard/holidays/add/',
        views.holiday_add,
        name='holiday_add'
    ),
    path(
        'admin-dashboard/holidays/<int:holiday_id>/edit/',
        views.holiday_edit,
        name='holiday_edit'
    ),
    path(
        'admin-dashboard/holidays/<int:holiday_id>/delete/',
        views.holiday_delete,
        name='holiday_delete'
    ),

    path(
        'admin-dashboard/leave/<int:leave_id>/<str:status>/',
        views.leave_update_status,
        name='leave_update_status'
    ),

    path(
        'admin-dashboard/employees/<int:employee_id>/delete/',
        views.employee_delete,
        name='employee_delete'
    ),
    path(
        'admin-dashboard/employees/<int:employee_id>/edit/',
        views.employee_edit,
        name='employee_edit'
    ),
    path(
        'admin-dashboard/work-locations/',
        views.work_location_list,
        name='work_location_list'
    ),

    path(
        'admin-dashboard/work-locations/add/',
        views.work_location_add,
        name='work_location_add'
    ),

    path(
        'admin-dashboard/work-locations/<int:location_id>/edit/',
        views.work_location_edit,
        name='work_location_edit'
    ),

    path(
        'admin-dashboard/work-locations/<int:location_id>/delete/',
        views.work_location_delete,
        name='work_location_delete'
    ),
    
    # CSV Export and Import Endpoints
    path('admin-dashboard/employees/export/csv/', views.employee_export_csv, name='employee_export_csv'),
    path('employees/export/csv/', views.employee_export_csv, name='employee_export_csv_alt'),
    path('admin-dashboard/employees/import/sample-csv/', views.employee_sample_csv, name='employee_sample_csv'),
    path('employees/import/sample-csv/', views.employee_sample_csv, name='employee_sample_csv_alt'),
    path('admin-dashboard/employees/import/csv/', views.employee_import_csv, name='employee_import_csv'),
    path('employees/import/csv/', views.employee_import_csv, name='employee_import_csv_alt'),
    path('admin-dashboard/attendance/export/csv/', views.admin_attendance_export_csv, name='admin_attendance_export_csv'),
    path('admin-attendance/export/csv/', views.admin_attendance_export_csv, name='admin_attendance_export_csv_alt'),
    path('admin-dashboard/payroll/export/csv/', views.payroll_export_csv, name='payroll_export_csv'),
    path('payroll/export/csv/', views.payroll_export_csv, name='payroll_export_csv_alt'),
    path('admin-dashboard/employees/add/', views.employee_add, name='employee_add'),
    path('run-migrations/', views.run_migrations_view, name='run_migrations_root'),
    path('admin-dashboard/run-migrations/', views.run_migrations_view, name='run_migrations'),
    path('admin-dashboard/attendance/regularizations/', views.admin_regularization_list, name='admin_regularizations'),
    path('admin-dashboard/attendance/regularizations/<int:regularization_id>/<str:status>/', views.admin_regularization_action, name='admin_regularization_action'),
    path('admin-dashboard/employees/<int:employee_id>/toggle-status/', views.employee_toggle_status, name='employee_toggle_status'),
    path('admin-dashboard/employees/<int:employee_id>/deactivate/', views.employee_delete, name='employee_deactivate'),
    path('admin-dashboard/employees/<int:employee_id>/reactivate/', views.employee_toggle_status, name='employee_reactivate'),
    path('attendance/regularize/', views.attendance_regularize, name='attendance_regularize'),

    path('leave/', views.leave_apply, name='leave_apply'),
    path('attendance/', views.attendance, name='attendance'),
    path('biometric/register/options/', views.biometric_register_options, name='biometric_register_options'),
    path('biometric/register/verify/', views.biometric_register_verify, name='biometric_register_verify'),
    path('biometric/auth/options/', views.biometric_auth_options, name='biometric_auth_options'),
    path('biometric/auth/verify/', views.biometric_auth_verify, name='biometric_auth_verify'),
    path('admin-dashboard/biometrics/', views.admin_biometric_list, name='admin_biometric_list'),
    path('admin-dashboard/biometrics/<int:cred_id>/delete/', views.admin_biometric_delete, name='admin_biometric_delete'),

    # AI-Powered Resume Screening (ATS) Routes
    path('admin-dashboard/ats/', views.ats_dashboard, name='ats_dashboard'),
    path('admin-dashboard/ats/jobs/create/', views.ats_job_create, name='ats_job_create'),
    path('admin-dashboard/ats/jobs/<int:job_id>/', views.ats_job_detail, name='ats_job_detail'),
    path('admin-dashboard/ats/jobs/<int:job_id>/toggle/', views.ats_job_toggle, name='ats_job_toggle'),
    path('admin-dashboard/ats/jobs/<int:job_id>/upload/', views.ats_upload_resumes, name='ats_upload_resumes'),
    path('admin-dashboard/ats/jobs/<int:job_id>/auto-shortlist/', views.ats_auto_shortlist, name='ats_auto_shortlist'),
    path('admin-dashboard/ats/jobs/<int:job_id>/export/csv/', views.ats_export_csv, name='ats_export_csv'),
    path('admin-dashboard/ats/candidates/<int:candidate_id>/status/<str:status>/', views.ats_candidate_status, name='ats_candidate_status'),
    path('admin-dashboard/ats/candidates/<int:candidate_id>/delete/', views.ats_candidate_delete, name='ats_candidate_delete'),
]
