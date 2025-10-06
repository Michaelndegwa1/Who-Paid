from django import forms
from .models import UploadedPDF


class PDFUploadForm(forms.ModelForm):
    """Form for uploading PDF files"""
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter PDF password (if encrypted)'
        }),
        required=False,
        label='PDF Password'
    )
    
    class Meta:
        model = UploadedPDF
        fields = ['file']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf'
            })
        }
        labels = {
            'file': 'Upload M-Pesa Statement PDF'
        }


class DateFilterForm(forms.Form):
    """Form for filtering transactions by date range"""
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        required=False,
        label='Start Date'
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        required=False,
        label='End Date'
    )


class SenderFilterForm(forms.Form):
    """Form for filtering by sender name"""
    sender_name = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter sender name (full or partial)'
        }),
        required=False,
        label='Sender Name'
    )


