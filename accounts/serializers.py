from clinique.models import Clinique
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Admin, Manager, Medecin, Receptionniste, Patient

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Returns JWT tokens + user info.
    """
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['user_type'] = user.user_type
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user

        data['user'] = {
            'id': user.id,
            'email': user.email,
            'firstname': user.firstname,
            'lastname': user.lastname,
            'user_type': user.user_type,
        }
        return data


class ManagerCreateSerializer(serializers.ModelSerializer):
    clinique_id = serializers.PrimaryKeyRelatedField(
        queryset=Clinique.objects.all(), source='clinique', write_only=True
    )

    class Meta:
        model = Manager
        fields = ['id', 'email', 'firstname', 'lastname', 'phone', 'password', 'clinique_id']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        clinique = validated_data.pop('clinique', None)
        password = validated_data.pop('password')
        manager = Manager.objects.create_user(**validated_data)
        manager.set_password(password)
        manager.user_type = 'MANAGER'
        manager.clinique = clinique
        manager.save()
        return manager

    def to_representation(self, instance):
        return {
            'id': instance.id,
            'email': instance.email,
            'firstname': instance.firstname,
            'lastname': instance.lastname,
            'clinique': instance.clinique.name if instance.clinique else None,
        }