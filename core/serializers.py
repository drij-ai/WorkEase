import re
from rest_framework import serializers
from .models import (
    Employee,
    Attendance,
    Leave,
    Payroll,
    BiometricCredential,
    AttendanceRegularization,
    JobPosting,
    CandidateApplication,
)


class EmployeeSerializer(serializers.ModelSerializer):
    contact_email = serializers.EmailField(read_only=True, allow_null=True)

    class Meta:
        model = Employee
        fields = [
            'id',
            'user',
            'employee_id',
            'name',
            'phone',
            'email',
            'contact_email',
            'department',
            'joining_date',
            'is_active',
            'relieving_date',
            'basic_salary',
            'hourly_rate',
            'salary_type',
        ]
        read_only_fields = ['id', 'contact_email', 'relieving_date']

    def validate_phone(self, value):
        cleaned = (value or '').strip()
        if not re.fullmatch(r'\d{10}', cleaned):
            raise serializers.ValidationError("Mobile number must be exactly 10 digits (0-9).")
        return cleaned

    def validate_email(self, value):
        if value is not None and str(value).strip() and '@' not in str(value):
            raise serializers.ValidationError("Email address must contain '@'.")
        return value


class AttendanceSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.name')

    class Meta:
        model = Attendance
        fields = [
            'id',
            'employee',
            'employee_name',
            'date',
            'check_in',
            'check_out',
            'working_hours',
            'break_hours',
            'status',
            'created_at',
        ]
        read_only_fields = ['id', 'working_hours', 'created_at']


class LeaveSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.name')

    class Meta:
        model = Leave
        fields = [
            'id',
            'employee',
            'employee_name',
            'leave_type',
            'from_date',
            'to_date',
            'reason',
            'status',
        ]
        read_only_fields = ['id']


# Alias for explicit naming compatibility
LeaveRequestSerializer = LeaveSerializer


class PayrollSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.name')

    class Meta:
        model = Payroll
        fields = [
            'id',
            'employee',
            'employee_name',
            'month',
            'year',
            'salary_type',
            'total_hours',
            'hourly_rate',
            'basic_salary',
            'bonus',
            'deductions',
            'gross_salary',
            'net_salary',
            'payment_status',
            'payment_gateway',
            'payment_order_id',
            'payment_id',
            'paid_at',
            'generated_at',
        ]
        read_only_fields = [
            'id',
            'generated_at',
        ]


class BiometricCredentialSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.name')

    class Meta:
        model = BiometricCredential
        fields = [
            'id',
            'employee',
            'employee_name',
            'credential_id',
            'device_name',
            'sign_count',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class AttendanceRegularizationSerializer(serializers.ModelSerializer):
    employee_name = serializers.ReadOnlyField(source='employee.name')
    employee_id_code = serializers.ReadOnlyField(source='employee.employee_id')

    class Meta:
        model = AttendanceRegularization
        fields = [
            'id',
            'employee',
            'employee_name',
            'employee_id_code',
            'attendance',
            'date',
            'requested_check_in',
            'requested_check_out',
            'reason',
            'status',
            'admin_remarks',
            'created_at',
            'reviewed_at',
        ]
        read_only_fields = ['id', 'attendance', 'created_at', 'reviewed_at']


class JobPostingSerializer(serializers.ModelSerializer):
    candidates_count = serializers.IntegerField(source='candidates.count', read_only=True)

    class Meta:
        model = JobPosting
        fields = [
            'id',
            'title',
            'department',
            'location',
            'employment_type',
            'experience_required',
            'required_skills',
            'description',
            'shortlist_threshold',
            'is_active',
            'candidates_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'candidates_count', 'created_at', 'updated_at']


class CandidateApplicationSerializer(serializers.ModelSerializer):
    job_title = serializers.ReadOnlyField(source='job.title')

    class Meta:
        model = CandidateApplication
        fields = [
            'id',
            'job',
            'job_title',
            'candidate_name',
            'candidate_email',
            'candidate_phone',
            'resume_filename',
            'resume_text',
            'match_score',
            'semantic_score',
            'skill_score',
            'experience_years',
            'matched_skills',
            'missing_skills',
            'extracted_entities',
            'ai_summary',
            'nlp_engine',
            'status',
            'auto_shortlisted',
            'screened_at',
        ]
        read_only_fields = [
            'id',
            'job_title',
            'match_score',
            'semantic_score',
            'skill_score',
            'experience_years',
            'matched_skills',
            'missing_skills',
            'extracted_entities',
            'ai_summary',
            'nlp_engine',
            'auto_shortlisted',
            'screened_at',
        ]


class ResumeScreenRequestSerializer(serializers.Serializer):
    resume_text = serializers.CharField(required=False, allow_blank=True)
    resume_file = serializers.FileField(required=False)
    candidate_name = serializers.CharField(required=False, allow_blank=True)
