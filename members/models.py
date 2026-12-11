from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    """Extended user profile for StayFinder members."""

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    photo = models.ImageField(upload_to='profiles/', blank=True)

    def __str__(self):
        return self.user.username
