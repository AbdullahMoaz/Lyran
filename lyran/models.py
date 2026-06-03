from django.db import models
from django.contrib.auth.models import AbstractUser, User
from django.conf import settings
from django.utils import timezone


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    profile_picture = models.ImageField(
        upload_to='profile_pics/',
        null=True,
        blank=True,
        default='profile_pics/default.jpg' 
    )
    dark_mode = models.BooleanField(default=False)
    email_notifications = models.BooleanField(default=True)
    last_generated_content = models.TextField(default='{}')
    tokens_remaining = models.IntegerField(default=10000)

    def __str__(self):
        return self.user.username

    @property
    def total_reviews(self):
        return GeneratedContent.objects.filter(user=self.user).count()

    @property
    def total_content(self):
        return GeneratedContent.objects.filter(user=self.user).count()

    @property
    def tokens_used(self):
        total_limit = 10000
        spent = total_limit - (self.tokens_remaining or 0)
        return max(spent, 0)

    @property
    def usage_percentage(self):
        total_limit = 10000
        return min((self.tokens_used / total_limit) * 100, 100) if total_limit > 0 else 0





class GeneratedContent(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    movie_title = models.CharField(max_length=200)
    content = models.TextField()
    tokens_used = models.IntegerField(default=30)  # Fixed 30 tokens per review
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review: - {self.user.username}"

    @property
    def snippet(self):
        return self.content[:150]

    @property
    def token_cost(self):
        """Fixed token cost for movie reviews"""
        return 30  
