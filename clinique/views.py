from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import Clinique
from .serializers import CliniqueSerializer
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from accounts.models import User

class CliniqueListView(generics.ListAPIView):
    queryset = Clinique.objects.all()
    serializer_class = CliniqueSerializer
    permission_classes = [permissions.IsAuthenticated]

class CliniqueCreateView(generics.CreateAPIView):
    queryset = Clinique.objects.all()
    serializer_class = CliniqueSerializer
    permission_classes = [permissions.IsAuthenticated]

class CliniqueUpdateView(generics.UpdateAPIView):
    queryset = Clinique.objects.all()
    serializer_class = CliniqueSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'pk'

    def update(self, request, *args, **kwargs):
        # Only allow updating basic clinic fields
        allowed_fields = {'name', 'address', 'phone', 'email'}
        update_data = {k: v for k, v in request.data.items() if k in allowed_fields}
        
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=update_data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        return Response(serializer.data)

class CliniqueDeleteView(generics.DestroyAPIView):
    queryset = Clinique.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'pk'

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def all_assignments(request):
    # Get all clinic-manager relationships
    assignments = []
    for clinic in Clinique.objects.all():
        for manager in clinic.managers.all():
            assignments.append({
                'clinic_id': clinic.id,
                'manager_id': manager.id
            })
    return Response(assignments)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_managers_to_clinique(request, pk):
    try:
        clinique = Clinique.objects.get(pk=pk)
    except Clinique.DoesNotExist:
        return Response({'error': 'Clinique non trouvée'}, status=status.HTTP_404_NOT_FOUND)

    if not request.user.is_superuser:
        return Response({'error': 'Accès refusé'}, status=status.HTTP_403_FORBIDDEN)

    manager_ids = request.data.get('manager_ids', [])
    if not manager_ids:
        return Response({'error': 'Aucun manager spécifié'}, status=status.HTTP_400_BAD_REQUEST)

    managers = User.objects.filter(id__in=manager_ids, user_type='MANAGER')
    if managers.count() != len(manager_ids):
        return Response({'error': 'Certains utilisateurs ne sont pas des managers'}, status=status.HTTP_400_BAD_REQUEST)

    clinique.managers.set(managers)
    clinique.save()

    return Response({
        'message': 'Managers assignés avec succès',
        'clinique': CliniqueSerializer(clinique).data
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_manager_clinics(request, pk):
    # Vérifie que c'est le manager ou un superadmin
    if request.user.id != pk and request.user.user_type != 'SUPERADMIN':
        return Response({"error": "Accès refusé"}, status=status.HTTP_403_FORBIDDEN)

    try:
        manager = User.objects.get(id=pk, user_type='MANAGER')
    except User.DoesNotExist:
        return Response({"error": "Manager non trouvé"}, status=status.HTTP_404_NOT_FOUND)

    cliniques = manager.cliniques_administrees.all()
    serializer = CliniqueSerializer(cliniques, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def assign_clinics_to_manager(request, pk):
    try:
        manager = User.objects.get(pk=pk, user_type='MANAGER')
    except User.DoesNotExist:
        return Response({'error': 'Manager not found'}, status=status.HTTP_404_NOT_FOUND)

    clinic_ids = request.data.get('clinic_ids', [])
    clinics = Clinique.objects.filter(id__in=clinic_ids)

    manager.cliniques_administrees.set(clinics)
    return Response({'message': 'Clinics successfully assigned to manager'})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def remove_manager_from_clinique(request, pk):
    try:
        clinique = Clinique.objects.get(pk=pk)
    except Clinique.DoesNotExist:
        return Response({'error': 'Clinique non trouvée'}, status=status.HTTP_404_NOT_FOUND)

    manager_id = request.data.get('manager_id')
    if not manager_id:
        return Response({'error': 'ID du gestionnaire manquant'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        manager = User.objects.get(id=manager_id, user_type='MANAGER')
    except User.DoesNotExist:
        return Response({'error': 'Gestionnaire non trouvé'}, status=status.HTTP_404_NOT_FOUND)

    clinique.managers.remove(manager)
    clinique.save()

    return Response({
        'message': 'Gestionnaire retiré avec succès',
        'clinique': CliniqueSerializer(clinique).data
    })