from rest_framework import serializers
from .models import Clinique



class CliniqueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Clinique
        fields = ['id', 'name', 'address', 'phone', 'email', 'tenant_id', 'created_at']
        read_only_fields = ['id', 'created_at']