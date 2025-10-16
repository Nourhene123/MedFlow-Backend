# accounts/views.py
from accounts.permissions import IsAdminUserType
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.permissions import AllowAny
from rest_framework import status, generics
from .serializers import CustomTokenObtainPairSerializer
from rest_framework.permissions import IsAuthenticated
from .serializers import ManagerCreateSerializer
from .models import Manager

class LoginView(TokenObtainPairView):
    permission_classes = [AllowAny]
    serializer_class = CustomTokenObtainPairSerializer

class ManagerCreateView(generics.CreateAPIView):
    queryset = Manager.objects.all()
    serializer_class = ManagerCreateSerializer
    permission_classes = [IsAuthenticated,IsAdminUserType]