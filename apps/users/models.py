from django.db import models
from django.contrib.auth.models import User


class DoctorProfile(models.Model):
    # Связь один-к-одному: у каждого User есть ровно один DoctorProfile
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,  # Удалим профиль, если удалим пользователя
        related_name='doctor_profile'
    )
    license_number = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Номер лицензии'
    )
    specialization = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Специализация'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Профиль врача'
        verbose_name_plural = 'Профили врачей'

    def __str__(self):
        return f'Врач: {self.user.get_full_name() or self.user.username}'