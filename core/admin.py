from django.contrib import admin
from .models import (
    Employee,
    Attendance,
    Payroll,
    Leave,
    WorkLocation,
    BiometricCredential,
    AttendanceRegularization,
    JobPosting,
    CandidateApplication,
)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):

    list_display = (
        'employee_id',
        'name',
        'department',
        'phone',
        'salary_type',
        'basic_salary',
        'joining_date',
        'is_active',
        'relieving_date',
    )

    search_fields = (
        'employee_id',
        'name',
        'phone',
        'department',
    )

    list_filter = (
        'is_active',
        'department',
        'salary_type',
    )

    ordering = (
        'name',
    )


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):

    list_display = (
        'employee',
        'date',
        'check_in',
        'check_out',
        'working_hours',
        'status',
    )

    search_fields = (
        'employee__name',
        'employee__employee_id',
    )

    list_filter = (
        'status',
        'date',
    )

    ordering = (
        '-date',
        '-check_in',
    )


@admin.register(Payroll)
class PayrollAdmin(admin.ModelAdmin):

    list_display = (
        'employee',
        'month',
        'year',
        'salary_type',
        'total_hours',
        'gross_salary',
        'net_salary',
    )

    search_fields = (
        'employee__name',
        'employee__employee_id',
    )

    list_filter = (
        'salary_type',
        'month',
        'year',
    )

    ordering = (
        '-year',
        '-month',
    )


@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):

    list_display = (
        'employee',
        'leave_type',
        'from_date',
        'to_date',
        'status',
        'created_at',
    )

    search_fields = (
        'employee__name',
        'employee__employee_id',
    )

    list_filter = (
        'status',
        'leave_type',
    )

    ordering = (
        '-created_at',
    )


@admin.register(WorkLocation)
class WorkLocationAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'latitude',
        'longitude',
        'allowed_radius',
        'created_at',
    )

    search_fields = (
        'name',
    )

    list_filter = (
        'allowed_radius',
    )

    ordering = (
        'name',
    )

@admin.register(BiometricCredential)
class BiometricCredentialAdmin(admin.ModelAdmin):
    list_display = (
        'employee',
        'device_name',
        'credential_id',
        'sign_count',
        'created_at',
    )
    search_fields = (
        'employee__name',
        'employee__employee_id',
        'device_name',
        'credential_id',
    )
    list_filter = (
        'device_name',
        'created_at',
    )
    ordering = (
        '-created_at',
    )


@admin.register(AttendanceRegularization)
class AttendanceRegularizationAdmin(admin.ModelAdmin):
    list_display = (
        'employee',
        'date',
        'requested_check_in',
        'requested_check_out',
        'status',
        'created_at',
        'reviewed_at',
    )
    search_fields = (
        'employee__name',
        'employee__employee_id',
        'reason',
        'admin_remarks',
    )
    list_filter = (
        'status',
        'date',
    )
    ordering = (
        '-created_at',
    )


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'department',
        'employment_type',
        'experience_required',
        'shortlist_threshold',
        'is_active',
        'created_at',
    )
    search_fields = ('title', 'department', 'required_skills', 'description')
    list_filter = ('is_active', 'employment_type', 'department')
    ordering = ('-created_at',)


@admin.register(CandidateApplication)
class CandidateApplicationAdmin(admin.ModelAdmin):
    list_display = (
        'candidate_name',
        'candidate_email',
        'job',
        'match_score',
        'semantic_score',
        'skill_score',
        'status',
        'auto_shortlisted',
        'screened_at',
    )
    search_fields = ('candidate_name', 'candidate_email', 'resume_filename', 'ai_summary')
    list_filter = ('status', 'auto_shortlisted', 'job')
    ordering = ('-match_score', '-screened_at')
