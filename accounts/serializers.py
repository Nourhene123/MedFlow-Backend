from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, Manager, Medecin, Receptionniste, Patient, PermissionEnum
from .services import create_typed_user

from clinique.models import Clinique
from appointment.models import DoctorAvailability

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
        return create_typed_user(password=password, user_type='MANAGER', clinique=clinique, **validated_data)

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
        return create_typed_user(password=password, **validated_data)
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance

# serializers.py
class MedecinCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)
    availabilities = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False  # Optionnel, mais on gère côté frontend
    )

    class Meta:
        model = Medecin
        fields = [
            'email', 'password', 'firstname', 'lastname', 'phone',
            'speciality', 'consultation_fee', 'experience_years',
            'clinique', 'availabilities'  # AJOUTÉ
        ]
        # SUPPRIME 'availability' de la liste

    def create(self, validated_data):
        availabilities = validated_data.pop('availabilities', [])
        password = validated_data.pop('password')
        clinique = validated_data.pop('clinique')

        doctor = Medecin(**validated_data)
        doctor.user_type = 'DOCTOR'
        doctor.clinique = clinique
        doctor.set_password(password)
        doctor.save()

        # Crée les créneaux
        for slot in availabilities:
            DoctorAvailability.objects.create(
                medecin=doctor,
                day_of_week=slot['day_of_week'],
                start_time=slot['start_time'],
                end_time=slot['end_time'],
                duration_per_slot=slot['duration_per_slot'],
                is_active=True
            )
        return doctor

    def update(self, instance, validated_data):
        validated_data.pop('email', None)
        validated_data.pop('password', None)
        validated_data.pop('availabilities', None)  
        return super().update(instance, validated_data)
class MedecinSerializer(serializers.ModelSerializer):
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)
    fullname = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = Medecin
        fields = [
            'id', 'email', 'firstname', 'lastname', 'phone',
            'speciality', 'consultation_fee', 'experience_years',
            'clinique', 'clinique_name', 'fullname'
        ]
        read_only_fields = ['id', 'clinique_name', 'fullname']
class PatientCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        min_length=6,
        required=False,      # NON REQUIS EN UPDATE
        allow_blank=True     # PERMET ""
    )
    firstname = serializers.CharField(max_length=100)
    lastname = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=20, allow_blank=True)
    gender = serializers.CharField(max_length=20, allow_blank=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    address = serializers.CharField(allow_blank=True)
    blood_type = serializers.CharField(max_length=5, allow_blank=True)
    emergency_contact = serializers.CharField(max_length=100, allow_blank=True)
    insurance_provider = serializers.CharField(max_length=100, allow_blank=True)
    insurance_number = serializers.CharField(max_length=100, allow_blank=True)
    
    clinique_id = serializers.PrimaryKeyRelatedField(
        queryset=Clinique.objects.all(),
        source='clinique',
        write_only=True,
        required=True
    )

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        patient = Patient(**validated_data)
        patient.user_type = 'PATIENT'
        patient.set_password(password or Patient.objects.make_random_password())
        patient.save()
        return patient

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)  
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:  # Seulement si fourni
            instance.set_password(password)
        instance.save()
        return instance


class PatientSerializer(serializers.ModelSerializer):
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)
    fullname = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = Patient
        fields = [
            'id', 'email', 'firstname', 'lastname', 'phone', 'gender',
            'date_of_birth', 'blood_type', 'emergency_contact',
            'insurance_provider', 'insurance_number',
            'clinique', 'clinique_name', 'fullname'
        ]


# === RÉCEPTIONNISTE ===
class ReceptionnisteCreateSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)
    firstname = serializers.CharField(max_length=100)
    lastname = serializers.CharField(max_length=100)
    phone = serializers.CharField(max_length=20, allow_blank=True)
    work_shift = serializers.CharField(max_length=100)
    desk_number = serializers.CharField(max_length=20)
    clinique_id = serializers.PrimaryKeyRelatedField(
        queryset=Clinique.objects.all(),
        source='clinique',
        write_only=True
    )

    def create(self, validated_data):
        password = validated_data.pop('password')
        recep = Receptionniste(**validated_data)
        recep.user_type = 'RECEPTIONIST'
        recep.set_password(password)
        recep.save()
        return recep

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class ReceptionnisteSerializer(serializers.ModelSerializer):
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)
    fullname = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = Receptionniste
        fields = [
            'id', 'email', 'firstname', 'lastname', 'phone',
            'work_shift', 'desk_number', 'clinique', 'clinique_name', 'fullname'
        ]


class AssignDoctorSerializer(serializers.Serializer):
    doctor_id = serializers.IntegerField()


class PatientSimpleSerializer(serializers.ModelSerializer):
    """Sérialiseur simplifié pour la page factures"""
    clinique_name = serializers.CharField(source='clinique.name', read_only=True)
    
    class Meta:
        model = Patient
        fields = [
            'id', 'firstname', 'lastname', 'email', 'phone',
            'date_joined', 'clinique', 'clinique_name'  # date_joined au lieu de created_at
        ]
        read_only_fields = ['date_joined']
