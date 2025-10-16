# accounts/models.py
from django.utils import timezone
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils.translation import gettext_lazy as _

from clinique.models import Clinique

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("L'email doit être défini")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.is_active = True
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Used only for the initial Admin creation.
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        return self.create_user(email, password, **extra_fields)
    
class User(AbstractBaseUser, PermissionsMixin):
    USER_TYPES = [
        ('ADMIN', 'Admin'),
        ('MANAGER', 'Manager'),
        ('DOCTOR', 'Médecin'),
        ('RECEPTIONIST', 'Réceptionniste'),
        ('PATIENT', 'Patient'),
    ]
    user_type = models.CharField(max_length=20, choices=USER_TYPES)
    email = models.EmailField(unique=True)
    firstname = models.CharField(max_length=100, blank=True)
    lastname = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    gender = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    clinique = models.ForeignKey("clinique.Clinique", on_delete=models.CASCADE)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        abstract = False

    def __str__(self):
        return self.email
    
class Admin():
    user_type = models.CharField(max_length=20, default='ADMIN')
    email = models.EmailField(unique=True)
    firstname = models.CharField(max_length=100, blank=True)
    lastname = models.CharField(max_length=100, blank=True)
    is_super_admin = models.BooleanField(default=True)
    last_login_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Admin"

class Manager(User):
    class Meta:
        verbose_name = "Manager"


class Medecin(User):
    speciality = models.CharField(max_length=100)
    consultation_fee = models.FloatField(default=0.0)
    experience_years = models.PositiveIntegerField(default=0)
    availability = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Médecin"


class Receptionniste(User):
    work_shift = models.CharField(max_length=100)
    desk_number = models.CharField(max_length=20)

    class Meta:
        verbose_name = "Réceptionniste"


class Patient(User):
    blood_type = models.CharField(max_length=5, blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True)
    insurance_provider = models.CharField(max_length=100, blank=True)
    insurance_number = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = "Patient"