from rest_framework import serializers
from .models import Clinique
from accounts.serializers import UserSerializer
from django.contrib.auth import get_user_model

User = get_user_model()

class CliniqueSerializer(serializers.ModelSerializer):
    admins = UserSerializer(many=True, read_only=True)
    admin_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        write_only=True,
        queryset=User.objects.all(),
        required=False
    )

    class Meta:
        model = Clinique
        fields = [
            'id', 'tenant_id', 'name', 'address', 'phone', 'email',
            'created_at', 'admins', 'admin_ids'
        ]
        read_only_fields = ['tenant_id', 'id', 'created_at']

    def create(self, validated_data):
        admin_ids = validated_data.pop('admin_ids', [])
        # tenant_id est généré dans le modèle
        clinique = Clinique.objects.create(**validated_data)
        if admin_ids:
            clinique.admins.set(admin_ids)
        return clinique

    def update(self, instance, validated_data):
        admin_ids = validated_data.pop('admin_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if admin_ids is not None:
            instance.admins.set(admin_ids)
        return instance