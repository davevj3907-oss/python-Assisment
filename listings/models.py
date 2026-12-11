from django.contrib.auth.models import User
from django.db import models


class Locality(models.Model):
    """A neighbourhood/locality within a city where PGs are located."""

    name = models.CharField(max_length=60)
    city = models.CharField(max_length=40)

    class Meta:
        verbose_name_plural = 'Localities'

    def __str__(self):
        return f"{self.name}, {self.city}"


class PG(models.Model):
    """A Paying Guest or Hostel property listing."""

    GENDER_CHOICES = [
        ('Boys', 'Boys'),
        ('Girls', 'Girls'),
        ('Any', 'Any'),
    ]

    name = models.CharField(max_length=80)
    locality = models.ForeignKey(Locality, on_delete=models.CASCADE)
    monthly_rent = models.PositiveIntegerField()
    gender_type = models.CharField(max_length=10, choices=GENDER_CHOICES)
    available_beds = models.PositiveSmallIntegerField()
    photo = models.ImageField(upload_to='pg_photos/', blank=True)
    owner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.name


class Booking(models.Model):
    """A bed reservation booking with token payment status."""

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    ]

    tenant = models.ForeignKey(User, on_delete=models.CASCADE)
    pg = models.ForeignKey(PG, on_delete=models.CASCADE)
    token_amount = models.PositiveIntegerField(default=1000)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='pending',
    )
    stripe_session_id = models.CharField(max_length=255, blank=True)
    razorpay_order_id = models.CharField(max_length=255, blank=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.tenant.username} - {self.pg.name} ({self.status})"
