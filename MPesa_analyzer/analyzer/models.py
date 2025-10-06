from django.db import models
from django.contrib.auth.models import User

class UploadedPDF(models.Model):
    """Store uploaded PDF files"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    file = models.FileField(upload_to='uploads/pdfs/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False)
    
    def __str__(self):
        return f"PDF uploaded at {self.uploaded_at}"
    
    class Meta:
        ordering = ['-uploaded_at']


class Transaction(models.Model):
    """Store parsed M-Pesa transactions"""
    pdf = models.ForeignKey(UploadedPDF, on_delete=models.CASCADE, related_name='transactions')
    date = models.DateTimeField()
    sender_name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.sender_name} - Ksh {self.amount} on {self.date.strftime('%Y-%m-%d')}"
    
    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['date']),
            models.Index(fields=['sender_name']),
        ]
