from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, Manager, Medecin, Receptionniste, Patient, PermissionEnum
from clinique.models import Clinique

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Add basic user info inside the JWT response payload."""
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
            'clinique': user.clinique.name if user.clinique else None,
            'permissions': user.permissions or []
        }
        return data

class PermissionActionSerializer(serializers.Serializer):
    permission = serializers.ChoiceField(choices=[(p.value, p.name) for p in PermissionEnum])

class ManagerCreateSerializer(serializers.ModelSerializer):
    clinique_id = serializers.PrimaryKeyRelatedField(
        queryset=Clinique.objects.all(), 
        source='clinique', 
        write_only=True,
        required=False
    )

    class Meta:
        model = Manager
        fields = ['id', 'email', 'firstname', 'lastname', 'phone', 'password', 'clinique_id']

    def create(self, validated_data):
        clinique = validated_data.pop('clinique', None)
        password = validated_data.pop('password', None)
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
    

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_null=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'firstname', 'lastname', 'user_type', 
            'phone', 'gender', 'address', 'date_of_birth', 'password',
            'permissions', 'clinique', 'is_active', 'created_at'
        ]
        read_only_fields = ['created_at']

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        user = User.objects.create(**validated_data)
        if password is not None:
            user.set_password(password)
            user.save()             
        return user
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance