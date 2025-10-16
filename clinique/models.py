from django.db import models

# Create your models here.
class Clinique(models.Model):
    tenant_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True) 
    created_at = models.DateTimeField(auto_now_add=True)
