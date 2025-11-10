from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Invoice
from .serializers import InvoiceSerializer
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum, Patient


class InvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_queryset(self):
        user = self.request.user
        if user.user_type == 'MANAGER':
            return Invoice.objects.filter(clinique__in=user.cliniques_administrees.all())
        return Invoice.objects.filter(clinique=user.clinique)

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value


class InvoiceCreateView(generics.CreateAPIView):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

    def perform_create(self, serializer):
        serializer.save(issued_by=self.request.user)


class InvoiceRetrieveView(generics.RetrieveAPIView):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value


class InvoiceUpdateView(generics.UpdateAPIView):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value


class InvoiceDeleteView(generics.DestroyAPIView):
    queryset = Invoice.objects.all()
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value


#  Factures par patient 
class PatientInvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_queryset(self):
        patient_id = self.kwargs['patient_id']
        patient = get_object_or_404(Patient, id=patient_id)

        user = self.request.user
        if user.user_type == 'MANAGER':
            if patient.clinique not in user.cliniques_administrees.all():
                return Invoice.objects.none()
        else:
            if patient.clinique != user.clinique:
                return Invoice.objects.none()

        return Invoice.objects.filter(patient=patient).order_by('-date_emission')

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value