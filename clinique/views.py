from accounts.permissions import IsAdminUserType
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Clinique
from .serializers import CliniqueSerializer

# Create your views here.
class CliniqueCreateView(generics.CreateAPIView):
    queryset = Clinique.objects.all()
    serializer_class = CliniqueSerializer
    permission_classes = [IsAuthenticated,IsAdminUserType]

class CliniqueDeleteView(generics.DestroyAPIView):
    queryset = Clinique.objects.all()
    serializer_class = CliniqueSerializer
    permission_classes = [IsAuthenticated, IsAdminUserType]