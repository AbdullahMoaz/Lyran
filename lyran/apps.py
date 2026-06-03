from django.apps import AppConfig


class LyranConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'lyran'
    
    def ready(self):
        """Initialize app when Django starts"""
