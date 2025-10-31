import uuid
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Clinique(models.Model):
    tenant_id = models.CharField(max_length=100, unique=True, editable=False)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Admins de la clinique
    admins = models.ManyToManyField(
        User,
        related_name='cliniques_administrees',
        blank=True
    )

    def save(self, *args, **kwargs):
        # Génère tenant_id uniquement à la création
        if not self.pk and not self.tenant_id:
            self.tenant_id = f"clin_{uuid.uuid4().hex[:8]}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name