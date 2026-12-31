import re
from django import forms
from .models import Employee, WorkLocation, Payroll, Holiday, Attendance


class EmployeeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
        self.fields['phone'].required = True

    class Meta:
        model = Employee
        fields = [
            'employee_id',
            'name',
            'email',
            'phone',
            'department',
            'joining_date',
            'basic_salary',
            'hourly_rate',
            'salary_type',
        ]

        widgets = {
            'employee_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Employee ID'
            }),

            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Employee Name'
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'official@company.com',
                'required': 'required',
            }),

            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '10-digit mobile number',
                'maxlength': '10',
                'minlength': '10',
                'pattern': '[0-9]{10}',
                'inputmode': 'numeric',
                'title': 'Enter an exact 10-digit mobile number',
                'required': 'required',
            }),

            'department': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Department'
            }),

            'joining_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'basic_salary': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Basic Salary'
            }),

            'hourly_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Hourly Rate'
            }),

            'salary_type': forms.Select(attrs={
                'class': 'form-select'
            }),
        }

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip()
        if not email or '@' not in email:
            raise forms.ValidationError("Please enter a valid email address containing '@'.")
        return email

    def clean_phone(self):
        phone = (self.cleaned_data.get('phone') or '').strip()
        if not re.fullmatch(r'\d{10}', phone):
            raise forms.ValidationError("Mobile number must be exactly 10 digits (0-9).")
        return phone


class WorkLocationForm(forms.ModelForm):
    class Meta:
        model = WorkLocation
        fields = [
            'name',
            'latitude',
            'longitude',
            'allowed_radius',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Office / Location Name'
            }),

            'latitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 22.3072',
                'step': 'any'
            }),

            'longitude': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 73.1812',
                'step': 'any'
            }),

            'allowed_radius': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Example: 100'
            }),
        }


class PayrollForm(forms.ModelForm):
    class Meta:
        model = Payroll
        fields = [
            'employee',
            'month',
            'year',
            'salary_type',
            'total_hours',
            'hourly_rate',
            'basic_salary',
            'bonus',
            'deductions',
            'payment_status',
        ]

        widgets = {
            'employee': forms.Select(attrs={
                'class': 'form-select'
            }),
            'month': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Month (1-12)',
                'min': 1,
                'max': 12
            }),
            'year': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Year'
            }),
            'salary_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'total_hours': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'hourly_rate': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'basic_salary': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'bonus': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'deductions': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'payment_status': forms.Select(attrs={
                'class': 'form-select'
            }),
        }


class HolidayForm(forms.ModelForm):
    class Meta:
        model = Holiday
        fields = [
            'title',
            'date',
            'holiday_type',
            'description',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Diwali, Eid, Christmas, Independence Day'
            }),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'holiday_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional details or notes about the holiday'
            }),
        }


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = [
            'employee',
            'date',
            'check_in',
            'check_out',
            'break_hours',
            'status',
        ]
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-select'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'check_in': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'check_out': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'break_hours': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.25', 'min': '0', 'max': '12'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean(self):
        cleaned = super().clean()
        check_in = cleaned.get('check_in')
        check_out = cleaned.get('check_out')
        break_hours = cleaned.get('break_hours')
        if check_in and check_out and check_out < check_in:
            self.add_error('check_out', 'Check-out time must be after check-in time.')
        if break_hours is not None and (break_hours < 0 or break_hours > 12):
            self.add_error('break_hours', 'Break hours must be between 0 and 12.')
        return cleaned
