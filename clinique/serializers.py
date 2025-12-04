from rest_framework import serializers
from .models import Clinique
from django.contrib.auth import get_user_model

User = get_user_model()

class ManagerMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'firstname', 'lastname', 'email']
        read_only = True

class CliniqueSerializer(serializers.ModelSerializer):
    managers = ManagerMiniSerializer(many=True, read_only=True)

    class Meta:
        model = Clinique
        fields = [
            'id', 'tenant_id', 'name', 'address', 'phone', 'email',
            'created_at', 'managers'
        ]
        read_only_fields = ['tenant_id', 'id', 'created_at', 'managers']

    def create(self, validated_data):
        # Create the clinic with basic fields
        return Clinique.objects.create(**validated_data)

    def update(self, instance, validated_data):
        # Only update basic clinic fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance
