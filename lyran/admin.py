from django.contrib import admin
from .models import UserProfile, GeneratedContent


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'tokens_remaining', 'dark_mode', 'email_notifications')
    search_fields = ('user__username', 'user__email')

