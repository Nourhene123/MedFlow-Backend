# accounts/views.py
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.permissions import IsAuthenticated
from rest_framework import viewsets, status, generics
from rest_framework.response import Response
from rest_framework.decorators import action
from .serializers import (
    CustomTokenObtainPairSerializer, ManagerCreateSerializer,
    UserSerializer, PermissionActionSerializer
)
from .models import PermissionEnum, User, Manager
from .permissions import IsManagerUserType, HasEnumPermission, IsAdminUserType

class LoginView(TokenObtainPairView):
    permission_classes = []
    serializer_class = CustomTokenObtainPairSerializer

class ManagerCreateView(generics.CreateAPIView):
    """
    Endpoint to create a Manager (only accessible to Admins).
    """
    queryset = Manager.objects.all()
    serializer_class = ManagerCreateSerializer
    permission_classes = [IsAuthenticated, IsAdminUserType]  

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