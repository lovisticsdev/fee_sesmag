from django.db import models

class Document(models.Model):
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='documents/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']  # Add this line

    def __str__(self):
        return self.title

class Analysis(models.Model):
    document = models.ForeignKey(Document, related_name='analyses', on_delete=models.CASCADE)
    fee_perspective_analysis = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Analysis of {self.document.title}"

class Conversation(models.Model):
    document = models.ForeignKey(Document, related_name='conversations', on_delete=models.CASCADE)
    message = models.TextField()
    is_fee = models.BooleanField()  # True if Fee's response, False if user message
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{'Fee' if self.is_fee else 'User'} message for {self.document.title}"