import uuid
from django.db import models
from django.contrib.auth.models import User


class Source(models.Model):
    SOURCE_TYPES = [
        ('pdf', 'PDF'),
        ('docx', 'Word Document'),
        ('audio', 'Audio File'),
        ('video', 'Video File'),
        ('youtube', 'YouTube Link'),
    ]

    STATUS = [
        ('pending',    'Pending'),
        ('processing', 'Processing'),
        ('completed',  'Completed'),   # ← was 'processed'
        ('failed',     'Failed'),      # ← was 'error'
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES)
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='sources/', null=True, blank=True)
    url = models.URLField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='pending')
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)


class Chunk(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(Source, on_delete=models.CASCADE, related_name='chunks')
    content_type = models.CharField(
        max_length=20,
        choices=[('text', 'Text'), ('table', 'Table'), ('image', 'Image')],
        default='text',
    )
    text = models.TextField()
    chunk_index = models.PositiveIntegerField()
    timestamp_start = models.FloatField(null=True, blank=True)
    timestamp_end = models.FloatField(null=True, blank=True)
    page_number = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)