from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class VideoStream(models.Model):
    title = models.CharField(max_length=200)
    video_id = models.CharField(max_length=50, unique=True)
    cloudfront_url = models.URLField()
    created_at = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)

    # Potential issue: missing __str__ method

    class Meta:
        ordering = ['-created_at']

class StreamingSession(models.Model):
    video_stream = models.ForeignKey(VideoStream, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField()

    # Potential issue: storing IP addresses without proper privacy considerations
