from rest_framework import generics, permissions
from rest_framework.response import Response
from .models import Clinique
from .serializers import CliniqueSerializer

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

class CliniqueDeleteView(generics.DestroyAPIView):
    queryset = Clinique.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'pk'