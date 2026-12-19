import logging
from rest_framework import viewsets, permissions, status as drf_status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, extend_schema_view

logger = logging.getLogger(__name__)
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
from .serializers import (
    EmployeeSerializer,
    AttendanceSerializer,
    LeaveSerializer,
    LeaveRequestSerializer,
    PayrollSerializer,
    BiometricCredentialSerializer,
    AttendanceRegularizationSerializer,
    JobPostingSerializer,
    CandidateApplicationSerializer,
    ResumeScreenRequestSerializer,
)


@extend_schema_view(
    list=extend_schema(summary="List all employees", tags=["Employees"]),
    retrieve=extend_schema(summary="Retrieve employee details", tags=["Employees"]),
    create=extend_schema(summary="Create a new employee", tags=["Employees"]),
    update=extend_schema(summary="Update full employee record", tags=["Employees"]),
    partial_update=extend_schema(summary="Partially update employee record", tags=["Employees"]),
    destroy=extend_schema(summary="Delete an employee", tags=["Employees"]),
)
class EmployeeViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Employee records.
    Requires authentication.
    """
    queryset = Employee.objects.select_related('user').all().order_by('employee_id')
    serializer_class = EmployeeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_destroy(self, instance):
        instance.soft_delete()


@extend_schema_view(
    list=extend_schema(summary="List attendance records", tags=["Attendance"]),
    retrieve=extend_schema(summary="Retrieve attendance record", tags=["Attendance"]),
    create=extend_schema(summary="Log attendance record", tags=["Attendance"]),
    update=extend_schema(summary="Update attendance record", tags=["Attendance"]),
    partial_update=extend_schema(summary="Partially update attendance record", tags=["Attendance"]),
    destroy=extend_schema(summary="Delete attendance record", tags=["Attendance"]),
)
class AttendanceViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Employee Attendance records.
    Requires authentication.
    """
    queryset = Attendance.objects.select_related('employee').all().order_by('-date', '-id')
    serializer_class = AttendanceSerializer
    permission_classes = [permissions.IsAuthenticated]


@extend_schema_view(
    list=extend_schema(summary="List leave requests", tags=["Leave Requests"]),
    retrieve=extend_schema(summary="Retrieve leave request details", tags=["Leave Requests"]),
    create=extend_schema(summary="Submit a new leave request", tags=["Leave Requests"]),
    update=extend_schema(summary="Update leave request", tags=["Leave Requests"]),
    partial_update=extend_schema(summary="Partially update leave request (e.g. approve/reject)", tags=["Leave Requests"]),
    destroy=extend_schema(summary="Delete leave request", tags=["Leave Requests"]),
)
class LeaveViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Employee Leave Requests.
    Requires authentication.
    """
    queryset = Leave.objects.select_related('employee').all().order_by('-from_date', '-id')
    serializer_class = LeaveSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        leave = serializer.save()
        try:
            from .email_utils import send_leave_submitted_email
            send_leave_submitted_email(leave)
        except Exception as e:
            logger.warning(f"Failed to dispatch leave submitted email in API: {e}")

    def perform_update(self, serializer):
        old_status = serializer.instance.status
        leave = serializer.save()
        if old_status != leave.status and leave.status in ['Approved', 'Rejected']:
            try:
                from .email_utils import send_leave_status_email
                send_leave_status_email(leave)
            except Exception as e:
                logger.warning(f"Failed to dispatch leave status email in API: {e}")


# Direct alias for LeaveRequestViewSet
LeaveRequestViewSet = LeaveViewSet


@extend_schema_view(
    list=extend_schema(summary="List payroll records", tags=["Payroll"]),
    retrieve=extend_schema(summary="Retrieve payroll record details", tags=["Payroll"]),
)
class PayrollViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only API for Employee Payroll records.
    Requires authentication.
    """
    queryset = Payroll.objects.select_related('employee').all().order_by('-year', '-month', '-id')
    serializer_class = PayrollSerializer
    permission_classes = [permissions.IsAuthenticated]



@extend_schema_view(
    list=extend_schema(summary="List registered biometric credentials", tags=["Biometrics"]),
    retrieve=extend_schema(summary="Retrieve biometric credential details", tags=["Biometrics"]),
)
class BiometricCredentialViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only API for employee WebAuthn biometric credentials.
    Requires authentication.
    """
    queryset = BiometricCredential.objects.select_related('employee').all().order_by('-created_at')
    serializer_class = BiometricCredentialSerializer
    permission_classes = [permissions.IsAuthenticated]


@extend_schema_view(
    list=extend_schema(summary="List attendance regularization requests", tags=["Attendance Regularization"]),
    retrieve=extend_schema(summary="Retrieve attendance regularization request", tags=["Attendance Regularization"]),
    create=extend_schema(summary="Submit attendance regularization request", tags=["Attendance Regularization"]),
    update=extend_schema(summary="Update regularization request", tags=["Attendance Regularization"]),
    partial_update=extend_schema(summary="Partially update regularization request", tags=["Attendance Regularization"]),
    destroy=extend_schema(summary="Delete regularization request", tags=["Attendance Regularization"]),
)
class AttendanceRegularizationViewSet(viewsets.ModelViewSet):
    """
    CRUD API for Employee Attendance Regularization (Missed Punch Correction) requests.
    Requires authentication.
    """
    queryset = AttendanceRegularization.objects.select_related('employee', 'attendance').all().order_by('-date', '-created_at')
    serializer_class = AttendanceRegularizationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        employee = serializer.validated_data.get('employee')
        if not employee and hasattr(self.request.user, 'employee'):
            employee = self.request.user.employee
            serializer.validated_data['employee'] = employee
        reg_date = serializer.validated_data.get('date')
        att = Attendance.objects.filter(employee=employee, date=reg_date).first()
        instance = serializer.save(employee=employee, attendance=att)
        try:
            from .email_utils import send_regularization_submitted_email
            send_regularization_submitted_email(instance)
        except Exception as e:
            logger.warning(f"Failed to dispatch regularization submitted email: {e}")

    @extend_schema(
        summary="Approve regularization request",
        description="Approves a pending attendance regularization request, automatically creating or updating the attendance record and recalculating working hours.",
        tags=["Attendance Regularization"]
    )
    @action(detail=True, methods=['post'], url_path='approve')
    def approve(self, request, pk=None):
        regularization = self.get_object()
        admin_remarks = request.data.get('admin_remarks', '')
        regularization.approve(admin_remarks=admin_remarks)
        try:
            from .email_utils import send_regularization_status_email
            send_regularization_status_email(regularization)
        except Exception as e:
            logger.warning(f"Failed to dispatch regularization approved email: {e}")
        return Response(self.get_serializer(regularization).data)

    @extend_schema(
        summary="Reject regularization request",
        description="Rejects a pending attendance regularization request.",
        tags=["Attendance Regularization"]
    )
    @action(detail=True, methods=['post'], url_path='reject')
    def reject(self, request, pk=None):
        regularization = self.get_object()
        admin_remarks = request.data.get('admin_remarks', '')
        regularization.reject(admin_remarks=admin_remarks)
        try:
            from .email_utils import send_regularization_status_email
            send_regularization_status_email(regularization)
        except Exception as e:
            logger.warning(f"Failed to dispatch regularization rejected email: {e}")
        return Response(self.get_serializer(regularization).data)


@extend_schema_view(
    list=extend_schema(summary="List ATS job postings", tags=["ATS Resume Screening"]),
    retrieve=extend_schema(summary="Retrieve ATS job posting", tags=["ATS Resume Screening"]),
    create=extend_schema(summary="Create ATS job posting", tags=["ATS Resume Screening"]),
    update=extend_schema(summary="Update ATS job posting", tags=["ATS Resume Screening"]),
    partial_update=extend_schema(summary="Partially update ATS job posting", tags=["ATS Resume Screening"]),
    destroy=extend_schema(summary="Delete ATS job posting", tags=["ATS Resume Screening"]),
)
class JobPostingViewSet(viewsets.ModelViewSet):
    """
    CRUD and AI Resume Screening API for ATS Job Postings.
    """
    queryset = JobPosting.objects.all().order_by('-created_at')
    serializer_class = JobPostingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        required_skills = serializer.validated_data.get('required_skills', '').strip()
        if not required_skills:
            from .ats_engine import extract_skills_from_text
            title = serializer.validated_data.get('title', '')
            desc = serializer.validated_data.get('description', '')
            required_skills = ', '.join(extract_skills_from_text(f"{title}\n{desc}"))
        serializer.save(created_by=self.request.user, required_skills=required_skills)

    @extend_schema(
        summary="Screen resume against job description",
        description="Parses uploaded resume file or raw resume text with NLP (spaCy & BERT), assigns a match percentage score, and auto-shortlists if above threshold.",
        request=ResumeScreenRequestSerializer,
        responses={201: CandidateApplicationSerializer},
        tags=["ATS Resume Screening"],
    )
    @action(detail=True, methods=['post'], url_path='screen-resume')
    def screen_resume(self, request, pk=None):
        job = self.get_object()
        resume_file = request.FILES.get('resume_file')
        resume_text = request.data.get('resume_text', '')
        candidate_name = request.data.get('candidate_name', '').strip()
        filename = ''

        if resume_file:
            from .ats_engine import extract_text_from_uploaded_file
            resume_text, filename = extract_text_from_uploaded_file(resume_file)

        if not resume_text or len(str(resume_text).strip()) < 15:
            return Response(
                {'error': 'Provide either a readable resume_file or resume_text (min 15 chars).'},
                status=drf_status.HTTP_400_BAD_REQUEST,
            )

        from .views import create_screened_candidate
        candidate = create_screened_candidate(job, str(resume_text), filename=filename)
        if candidate_name:
            candidate.candidate_name = candidate_name[:150]
            candidate.save(update_fields=['candidate_name'])

        return Response(
            CandidateApplicationSerializer(candidate).data,
            status=drf_status.HTTP_201_CREATED,
        )


@extend_schema_view(
    list=extend_schema(summary="List screened ATS candidates", tags=["ATS Resume Screening"]),
    retrieve=extend_schema(summary="Retrieve screened candidate details", tags=["ATS Resume Screening"]),
    partial_update=extend_schema(summary="Update candidate screening status", tags=["ATS Resume Screening"]),
    destroy=extend_schema(summary="Delete screened candidate", tags=["ATS Resume Screening"]),
)
class CandidateApplicationViewSet(viewsets.ModelViewSet):
    """
    API for viewing and updating AI-screened ATS Candidate Applications.
    """
    queryset = CandidateApplication.objects.select_related('job').all().order_by('-match_score', '-screened_at')
    serializer_class = CandidateApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        job = serializer.validated_data['job']
        resume_text = serializer.validated_data.get('resume_text', '')
        filename = serializer.validated_data.get('resume_filename', '')
        from .ats_engine import screen_resume_against_job
        from decimal import Decimal

        res = screen_resume_against_job(job, resume_text, filename=filename)
        serializer.save(
            match_score=Decimal(str(res['match_score'])),
            semantic_score=Decimal(str(res['semantic_score'])),
            skill_score=Decimal(str(res['skill_score'])),
            experience_years=(
                Decimal(str(res['experience_years']))
                if res['experience_years'] is not None
                else None
            ),
            matched_skills=res['matched_skills'],
            missing_skills=res['missing_skills'],
            extracted_entities=res['extracted_entities'],
            ai_summary=res['ai_summary'],
            nlp_engine=res['nlp_engine'],
            auto_shortlisted=res['auto_shortlisted'],
            status=serializer.validated_data.get('status') or res['status'],
        )

from django.contrib.auth import authenticate, get_user_model
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token

User = get_user_model()


class MobileLoginView(APIView):
    """
    Mobile app login endpoint: accepts email or username + password,
    returns DRF auth token + basic user/employee details.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(summary="Mobile Login", tags=["Auth"])
    def post(self, request):
        identifier = (request.data.get("username") or request.data.get("email") or "").strip()
        password = request.data.get("password") or ""

        if not identifier or not password:
            return Response(
                {"detail": "Please provide email/username and password."},
                status=drf_status.HTTP_400_BAD_REQUEST,
            )

        # Direct username authenticate try karo
        user = authenticate(request, username=identifier, password=password)

        # Jo email thi login karyu hoy to user shodhine authenticate karo
        if user is None and "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user:
                user = authenticate(request, username=matched_user.username, password=password)

        if user is None:
            return Response(
                {"detail": "Invalid email/username or password."},
                status=drf_status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"detail": "Your account is inactive. Contact admin."},
                status=drf_status.HTTP_403_FORBIDDEN,
            )

        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            "token": token.key,
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
        })
