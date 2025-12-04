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
from django.shortcuts import get_object_or_404, render
from rest_framework.views import APIView
from .models import User, Manager, Medecin, PermissionEnum, Patient, Receptionniste
from medical.models import MedicalFile
from .forms import SimpleUserCreationForm
from django.contrib import messages
from .serializers import PatientSimpleSerializer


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
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def patient_count_view(request):
    count = Patient.objects.count()
    return Response({'count': count})
# === PATIENTS ===
@api_view(['POST'])
@permission_classes([IsAuthenticated, HasEnumPermission])
def create_patient_view(request):
    user = request.user

    if user.user_type != 'RECEPTIONIST' and not user.has_permission_code('ADD_USER'):
        return Response({"error": "ADD_USER requis"}, status=403)

    data = request.data.copy()

    if user.user_type == 'RECEPTIONIST':
        if not user.clinique_id:
            return Response({"error": "Réceptionniste sans clinique"}, status=400)
        data['clinique_id'] = user.clinique_id

    serializer = PatientCreateSerializer(data=data)
    if serializer.is_valid():
        patient = serializer.save()

        MedicalFile.objects.get_or_create(
            patient=patient,
            defaults={'clinique': patient.clinique}
        )

        return Response({
            "message": "Patient créé",
            "patient": {
                "id": patient.id,
                "email": patient.email,
                "fullname": f"{patient.firstname} {patient.lastname}"
            }
        }, status=201)
    else:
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
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_patients_by_receptionniste_clinique(request):
    user = request.user

    # 1. Vérifie le type
    if user.user_type != 'RECEPTIONIST':
        return Response(
            {"error": f"Accès refusé. user_type = {user.user_type}"},
            status=status.HTTP_403_FORBIDDEN,
        )

    # 2. Récupère le profil Receptionniste
    try:
        recep = Receptionniste.objects.get(user_ptr=user)
    except Receptionniste.DoesNotExist:
        return Response(
            {"error": "Profil réceptionniste introuvable."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 3. Vérifie la clinique
    if not recep.clinique:
        return Response(
            {"error": "Aucune clinique assignée."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 4. Liste les patients
    patients = Patient.objects.filter(clinique=recep.clinique).order_by('-created_at')
    serializer = PatientSerializer(patients, many=True)

    return Response({
        "clinique": {
            "id": recep.clinique.id,
            "nom": recep.clinique.name,
            "tenant_id": recep.clinique.tenant_id
        },
        "patients": serializer.data
    })


def create_user_template_view(request):
    form = SimpleUserCreationForm(request.POST or None)
    created_user = None

    if request.method == 'POST' and form.is_valid():
        created_user = form.save()
        messages.success(request, f"Utilisateur {created_user.email} créé avec succès")
        form = SimpleUserCreationForm()

    return render(
        request,
        'accounts/create_user.html',
        {
            'form': form,
            'created_user': created_user,
        }
    )
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_medecins_by_receptionniste_clinique(request):
    user = request.user
    if user.user_type != 'RECEPTIONIST':
        return Response({"error": "Accès refusé"}, status=403)

    try:
        recep = Receptionniste.objects.get(user_ptr=user)
    except Receptionniste.DoesNotExist:
        return Response({"error": "Profil introuvable"}, status=400)

    if not recep.clinique:
        return Response({"error": "Aucune clinique"}, status=400)

    doctors = Medecin.objects.filter(clinique=recep.clinique).order_by('firstname')
    serializer = MedecinSerializer(doctors, many=True)
    return Response(serializer.data)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"message": "Successfully logged out"}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

class PatientDetailForStaffView(generics.RetrieveAPIView):
    """Vue POUR LE STAFF (réceptionnistes, managers) pour voir un patient"""
    serializer_class = PatientSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        patient_id = self.kwargs.get('pk')
        
        # Pour les réceptionnistes
        if user.user_type == 'RECEPTIONIST':
            if hasattr(user, 'clinique') and user.clinique:
                return Patient.objects.filter(
                    clinique=user.clinique,
                    id=patient_id
                )
        
        # Pour les managers
        elif user.user_type == 'MANAGER':
            return Patient.objects.filter(
                clinique__in=user.cliniques_administrees.all(),
                id=patient_id
            )
        
        # Pour les admins
        elif user.is_staff or user.is_superuser:
            return Patient.objects.filter(id=patient_id)
        
        return Patient.objects.none()
    
    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            return Response(serializer.data)
        except Patient.DoesNotExist:
            return Response(
                {"detail": "Patient non trouvé ou accès refusé."},
                status=status.HTTP_404_NOT_FOUND
            )


class PatientDetailForStaffSimpleView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        user = request.user
        
        try:
            # Trouver le patient (simplifié)
            if user.user_type == 'RECEPTIONIST':
                patient = Patient.objects.get(id=pk, clinique=user.clinique)
            elif user.user_type == 'MANAGER':
                patient = Patient.objects.get(id=pk, clinique__in=user.cliniques_administrees.all())
            else:
                patient = Patient.objects.get(id=pk)
            
            # ✅ RETOURNER SEULEMENT LES CHAMPS ESSENTIELS
            return Response({
                "id": patient.id,
                "firstname": patient.firstname,
                "lastname": patient.lastname,
                "email": patient.email,
                "phone": patient.phone,
                "clinique": {
                    "id": patient.clinique.id if patient.clinique else None,
                    "name": patient.clinique.name if patient.clinique else None
                }
            })
            
        except Patient.DoesNotExist:
            return Response({"error": "Patient non trouvé"}, status=404)