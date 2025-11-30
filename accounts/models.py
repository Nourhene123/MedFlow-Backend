# accounts/models.py
from enum import Enum
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.contrib.postgres.fields import ArrayField

class PermissionEnum(Enum):
    VIEW_PATIENTS = "VIEW_PATIENTS"
    MANAGE_APPOINTMENTS = "MANAGE_APPOINTMENTS"
    EDIT_CLINIC_INFO = "EDIT_CLINIC_INFO"
    VIEW_FINANCIAL_REPORTS = "VIEW_FINANCIAL_REPORTS"
    MANAGE_STAFF = "MANAGE_STAFF"
    ADD_USER = "ADD_USER"
    VIEW_USER = "VIEW_USER"
    UPDATE_USER = "UPDATE_USER"
    DELETE_USER = "DELETE_USER"
    MANAGE_BILLING = "MANAGE_BILLING"
    
    
    @classmethod
    def choices(cls):
        """Return choices usable in model fields: (value, name)"""
        return [(member.value, member.name) for member in cls]

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email must be provided")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('user_type', 'ADMIN')
        return self.create_user(email, password, **extra_fields)
    
    def make_random_password(self, length=10, allowed_chars='abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'):
        """Reintroduce removed Django helper for backward compatibility."""
        return get_random_string(length, allowed_chars)
    
class User(AbstractBaseUser, PermissionsMixin):
    USER_TYPES = [
        ('ADMIN', 'Admin'),
        ('MANAGER', 'Manager'),
        ('DOCTOR', 'Médecin'),
        ('RECEPTIONIST', 'Réceptionniste'),
        ('PATIENT', 'Patient'),
    ]
    email = models.EmailField(unique=True)
    firstname = models.CharField(max_length=100, blank=True)
    lastname = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    gender = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)

    user_type = models.CharField(max_length=20, choices=USER_TYPES)
    clinique = models.ForeignKey("clinique.Clinique", on_delete=models.CASCADE, null=True, blank=True)
    
    permissions = ArrayField(
        models.CharField(max_length=50, choices=[(tag.value, tag.name) for tag in PermissionEnum]),
        default=list,
        blank=True
    )

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_super_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        abstract = False
    
    def has_permission_code(self, perm_code: str):
        """
        Check if the user has a given permission code.
        Managers (user_type == 'MANAGER') are considered to have full control by design.
        """
        if self.user_type == 'MANAGER' or self.is_superuser:
            return True
        return perm_code in (self.permissions or [])

    def add_permission(self, perm_code: str):
        """Add an enum permission if not present."""
        if perm_code not in (self.permissions or []):
            self.permissions = list(self.permissions or []) + [perm_code]
            self.save(update_fields=['permissions'])

    def remove_permission(self, perm_code: str):
        """Remove an enum permission if present."""
        current = list(self.permissions or [])
        if perm_code in current:
            current.remove(perm_code)
            self.permissions = current
            self.save(update_fields=['permissions'])
    def get_full_name(self):
        """
        Retourne le prénom + nom de l'utilisateur.
        """
        full_name = f"{self.firstname} {self.lastname}"
        return full_name.strip()

    def get_short_name(self):
        """Retourne le prénom."""
        return self.firstname
    
class Admin(User):
    class Meta:
        verbose_name = "Admin"

class Manager(User):
    class Meta:
        verbose_name = "Manager"


class Medecin(User):
    speciality = models.CharField(max_length=100)
    consultation_fee = models.FloatField(default=0.0)
    experience_years = models.PositiveIntegerField(default=0)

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
    medecins = models.ManyToManyField('accounts.Medecin', related_name='patients', blank=True)

    class Meta:
        verbose_name = "Patient"