from rest_framework import serializers
from .models import Clinique
from django.contrib.auth import get_user_model

User = get_user_model()

class ManagerMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'firstname', 'lastname', 'email']


class CliniqueSerializer(serializers.ModelSerializer):
    managers = ManagerMiniSerializer(many=True, read_only=True)

    class Meta:
        model = Clinique
        fields = [
            'id', 'tenant_id', 'name', 'address', 'phone', 'email',
            'created_at', 'managers'
        ]
        read_only_fields = ['tenant_id', 'id', 'created_at']

    def create(self, validated_data):
        # tenant_id est généré automatiquement dans le modèle
        clinique = Clinique.objects.create(**validated_data)
        return clinique

    def update(self, instance, validated_data):
        manager_ids = validated_data.pop('manager_ids', None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        # If manager_ids are provided, update ManyToMany relation
        if manager_ids is not None:
            instance.managers.set(manager_ids)

        return instance
