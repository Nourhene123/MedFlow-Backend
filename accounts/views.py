from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import viewsets, status, generics
from rest_framework.response import Response
from rest_framework.decorators import action
from appointment.models import DoctorAvailability
from .serializers import MedecinSerializer,PatientSerializer,ReceptionnisteSerializer,ReceptionnisteCreateSerializer
from rest_framework import serializers
from .serializers import (
    CustomTokenObtainPairSerializer, ManagerCreateSerializer,
    UserSerializer, PermissionActionSerializer, PatientCreateSerializer
)
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.decorators import api_view, permission_classes
from .serializers import MedecinCreateSerializer
from .permissions import IsManagerUserType, HasEnumPermission, IsAdminUserType
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages

from .models import User, Manager, Medecin, PermissionEnum,Patient,Receptionniste, Admin

class LoginView(TokenObtainPairView):
    permission_classes = []
    serializer_class = CustomTokenObtainPairSerializer

class ManagerCreateView(generics.CreateAPIView):
    """
    Create a Manager – only Admins.
    """
    queryset = User.objects.all()                   
    serializer_class = ManagerCreateSerializer
    permission_classes = [IsAuthenticated, IsAdminUserType]
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        token['user_type'] = user.user_type 
        token['email'] = user.email
        token['user_id'] = user.id
        
        return token

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        mapping = {
            'list': PermissionEnum.VIEW_USER.value,
            'retrieve': PermissionEnum.VIEW_USER.value,
            'create': PermissionEnum.ADD_USER.value,
            'update': PermissionEnum.UPDATE_USER.value,
            'partial_update': PermissionEnum.UPDATE_USER.value,
            'destroy': PermissionEnum.DELETE_USER.value,
        }
        return mapping.get(self.action)

    def initial(self, request, *args, **kwargs):
        # set required_permission before DRF runs permission checks
        self.required_permission = self.get_required_permission_for_action()
        return super().initial(request, *args, **kwargs)

    @action(detail=True, methods=['post'], url_path='add-permission',
            permission_classes=[IsAuthenticated, IsManagerUserType])
    def add_permission(self, request, pk=None):
        user = self.get_object()
        serializer = PermissionActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        permission = serializer.validated_data['permission']
        user.add_permission(permission)
        return Response({'message': f'{permission} added to {user.email}.'}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='remove-permission',
            permission_classes=[IsAuthenticated, IsManagerUserType])
    def remove_permission(self, request, pk=None):
        user = self.get_object()
        serializer = PermissionActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        permission = serializer.validated_data['permission']
        user.remove_permission(permission)
        return Response({'message': f'{permission} removed from {user.email}.'}, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'], url_path='by-type/(?P<user_type>[^/.]+)')
    def get_by_user_type(self, request, user_type=None):
        """
        Example: GET /api/users/by-type/MANAGER/
        """
        valid_types = ['ADMIN', 'MANAGER', 'MEDECIN', 'RECEPTIONNISTE', 'PATIENT']
        if user_type.upper() not in valid_types:
            return Response(
                {"error": f"Type d'utilisateur invalide. Choisir parmi {valid_types}."},
                status=status.HTTP_400_BAD_REQUEST
            )

        users = User.objects.filter(user_type=user_type.upper())
        serializer = self.get_serializer(users, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def current_user_view(request):
    user = request.user

    # Vérifie que l'utilisateur a une clinique
    clinique_data = None
    if hasattr(user, 'clinique') and user.clinique:
        clinique_data = {
            "id": user.clinique.id,
            "name": user.clinique.name
        }

    return Response({
        "id": user.id,
        "email": user.email,
        "user_type": user.user_type,
        "clinique": clinique_data  
    })
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_medecin_view(request):
    # === PERMISSIONS ===
    if not request.user.has_permission_code('ADD_USER'):
        return Response(
            {"error": "Permission refusée. ADD_USER requis."},
            status=status.HTTP_403_FORBIDDEN
        )

    if request.user.user_type != 'MANAGER':
        return Response({"error": "Seul un manager peut créer un médecin."}, status=403)

    # === CLINIQUE DU MANAGER ===
    try:
        if hasattr(request.user, 'clinique') and request.user.clinique:
            manager_clinique = request.user.clinique
        elif hasattr(request.user, 'cliniques_administrees'):
            manager_clinique = request.user.cliniques_administrees.first()
        else:
            return Response(
                {"error": "Aucune clinique associée au manager."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not manager_clinique:
            return Response(
                {"error": "Aucune clinique associée au manager."},
                status=status.HTTP_400_BAD_REQUEST
            )
    except Exception as e:
        return Response({"error": f"Erreur interne: {str(e)}"}, status=500)

    # === DONNÉES + CLINIQUE ===
    data = request.data.copy()
    data['clinique'] = manager_clinique.id

    # === SÉRIALISEUR (FAIT LE SAVE) ===
    serializer = MedecinCreateSerializer(data=data)
    if not serializer.is_valid():
        print("ERREURS SERIALIZER:", serializer.errors)
        return Response({
            "error": "Données invalides",
            "details": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    # CE LIGNE FAIT LE CREATE → PAS BESOIN DE Medecin.objects.create()
    doctor = serializer.save()  # ← C'EST ICI QUE LE MÉDECIN EST CRÉÉ

    # === AJOUT DES DISPONIBILITÉS ===
    availabilities = data.get('availabilities', [])
    created_slots = []

    if availabilities:
        for slot in availabilities:
            try:
                DoctorAvailability.objects.create(
                    medecin=doctor,  # ← Utilise `doctor` du serializer
                    day_of_week=slot['day_of_week'],
                    start_time=slot['start_time'],
                    end_time=slot['end_time'],
                    duration_per_slot=slot['duration_per_slot'],
                    is_active=True
                )
                created_slots.append({
                    "day": slot['day_of_week'],
                    "from": slot['start_time'],
                    "to": slot['end_time'],
                    "duration": slot['duration_per_slot']
                })
            except Exception as e:
                print(f"Erreur création créneau: {e}")
                # Optionnel : rollback si critique
                # doctor.delete()
                # return Response({"error": "Créneau invalide"}, status=400)

    # === RÉPONSE ===
    return Response({
        "message": "Médecin créé avec succès",
        "doctor": {
            "id": doctor.id,
            "email": doctor.email,
            "fullname": f"{doctor.firstname} {doctor.lastname}",
            "clinique": manager_clinique.name,
            "availabilities_count": len(created_slots)
        },
        "availabilities": created_slots
    }, status=status.HTTP_201_CREATED)

@api_view(['PATCH'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def update_medecin_view(request, pk):
    medecin = get_object_or_404(Medecin, pk=pk)
    if not request.user.has_permission_code('UPDATE_USER'):
        return Response({"error": "UPDATE_USER requis"}, status=403)
    serializer = MedecinCreateSerializer(medecin, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response({"message": "Médecin mis à jour"})
    return Response(serializer.errors, status=400)

@api_view(['DELETE'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def delete_medecin_view(request, pk):
    medecin = get_object_or_404(Medecin, pk=pk)
    if not request.user.has_permission_code('DELETE_USER'):
        return Response({"error": "DELETE_USER requis"}, status=403)
    medecin.delete()
    return Response(status=204)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_medecins_view(request):
    medecins = Medecin.objects.all()
    serializer = MedecinSerializer(medecins, many=True)
    return Response(serializer.data)
# === PATIENTS ===
@api_view(['POST'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def create_patient_view(request):
    if not request.user.has_permission_code('ADD_USER'):
        return Response({"error": "ADD_USER requis"}, status=403)

    print("=== DEBUG REQUEST DATA ===")
    print("Raw data:", request.data)
    print("User:", request.user.email)

    serializer = PatientCreateSerializer(data=request.data)
    if serializer.is_valid():
        print("VALIDATED DATA:", serializer.validated_data)
        patient = serializer.save()
        return Response({
            "message": "Patient créé",
            "patient": {
                "id": patient.id,
                "email": patient.email,
                "fullname": f"{patient.firstname} {patient.lastname}"
            }
        }, status=201)
    else:
        print("=== VALIDATION ERRORS ===")
        print("Errors:", serializer.errors)
        return Response({
            "error": "Données invalides",
            "details": serializer.errors
        }, status=400)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_patients_view(request):
    # Filtrer par clinique du manager connecté
    queryset = Patient.objects.all()
    if request.user.user_type == 'MANAGER':
        queryset = queryset.filter(clinique__in=request.user.cliniques_administrees.all())
    serializer = PatientSerializer(queryset, many=True)
    return Response(serializer.data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def update_patient_view(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    if not request.user.has_permission_code('UPDATE_USER'):
        return Response({"error": "UPDATE_USER requis"}, status=403)

    serializer = PatientCreateSerializer(patient, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response({"message": "Patient mis à jour"})
    print("ERREURS PATCH:", serializer.errors)  
    return Response(serializer.errors, status=400)

@api_view(['DELETE'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def delete_patient_view(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    if not request.user.has_permission_code('DELETE_USER'):
        return Response({"error": "DELETE_USER requis"}, status=403)

    patient.delete()
    return Response(status=204)


# === RÉCEPTIONNISTES ===
@api_view(['POST'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def create_receptionniste_view(request):
    if not request.user.has_permission_code('ADD_USER'):
        return Response({"error": "ADD_USER requis"}, status=403)

    serializer = ReceptionnisteCreateSerializer(data=request.data)
    if serializer.is_valid():
        recep = serializer.save()
        return Response({
            "message": "Réceptionniste créée",
            "receptionniste": {
                "id": recep.id,
                "email": recep.email,
                "fullname": f"{recep.firstname} {recep.lastname}"
            }
        }, status=201)
    return Response(serializer.errors, status=400)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_receptionnistes_view(request):
    queryset = Receptionniste.objects.all()
    if request.user.user_type == 'MANAGER':
        queryset = queryset.filter(clinique__in=request.user.cliniques_administrees.all())
    serializer = ReceptionnisteSerializer(queryset, many=True)
    return Response(serializer.data)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def update_receptionniste_view(request, pk):
    recep = get_object_or_404(Receptionniste, pk=pk)
    if not request.user.has_permission_code('UPDATE_USER'):
        return Response({"error": "UPDATE_USER requis"}, status=403)

    serializer = ReceptionnisteCreateSerializer(recep, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response({"message": "Réceptionniste mise à jour"})
    return Response(serializer.errors, status=400)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def delete_receptionniste_view(request, pk):
    recep = get_object_or_404(Receptionniste, pk=pk)
    if not request.user.has_permission_code('DELETE_USER'):
        return Response({"error": "DELETE_USER requis"}, status=403)

    recep.delete()
    return Response(status=204)


# === ADMIN CREATION VIEW (HTML Template) ===
def create_admin_view(request):
    """
    View to create an admin user via HTML form.
    Accessible without authentication for initial setup.
    """
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '').strip()
        password_confirm = request.POST.get('password_confirm', '').strip()
        firstname = request.POST.get('firstname', '').strip()
        lastname = request.POST.get('lastname', '').strip()
        phone = request.POST.get('phone', '').strip()
        
        # Validation
        errors = []
        
        if not email:
            errors.append('Email is required.')
        elif User.objects.filter(email=email).exists():
            errors.append('A user with this email already exists.')
        
        if not password:
            errors.append('Password is required.')
        elif len(password) < 6:
            errors.append('Password must be at least 6 characters long.')
        
        if password != password_confirm:
            errors.append('Passwords do not match.')
        
        if not firstname:
            errors.append('First name is required.')
        
        if not lastname:
            errors.append('Last name is required.')
        
        if errors:
            return render(request, 'accounts/create_admin.html', {
                'errors': errors,
                'form_data': {
                    'email': email,
                    'firstname': firstname,
                    'lastname': lastname,
                    'phone': phone,
                }
            })
        
        try:
            # Create admin user
            admin = Admin.objects.create_superuser(
                email=email,
                password=password,
                firstname=firstname,
                lastname=lastname,
                phone=phone if phone else '',
                user_type='ADMIN',
                is_active=True,
                is_staff=True,
                is_superuser=True,
                is_super_admin=True
            )
            
            messages.success(request, f'Admin user "{admin.email}" created successfully!')
            return render(request, 'accounts/create_admin.html', {
                'success': True,
                'admin_email': admin.email,
                'message': f'Admin user created successfully! You can now login with email: {admin.email}'
            })
            
        except Exception as e:
            return render(request, 'accounts/create_admin.html', {
                'errors': [f'Error creating admin user: {str(e)}'],
                'form_data': {
                    'email': email,
                    'firstname': firstname,
                    'lastname': lastname,
                    'phone': phone,
                }
            })
    
    # GET request - show form
    return render(request, 'accounts/create_admin.html')