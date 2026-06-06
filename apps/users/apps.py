from django.apps import AppConfig

class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    # Было: name = 'users'
    # Стало: указываем полный путь
    name = 'apps.users'