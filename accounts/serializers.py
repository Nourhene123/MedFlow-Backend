from rest_framework import serializers
from .models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'phone_number']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        validated_data['role'] = 'PATIENT'  # Rôle par défaut pour l'inscription
        password = validated_data.pop('password')
        phone_number = validated_data.pop('phone_number', None)
        username = validated_data.pop('username')
        user = User.objects.create_user(
            username=username,
            email=validated_data['email'],
            password=password,
            role=validated_data['role'],
            phone_number=phone_number
        )
        return user