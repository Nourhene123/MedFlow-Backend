from decimal import Decimal, InvalidOperation

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Invoice
from .serializers import InvoiceSerializer
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum, Patient, Receptionniste
from appointment.models import Appointment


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


class PayAppointmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, appointment_id):
        appointment = get_object_or_404(
            Appointment.objects.select_related('patient', 'medecin', 'clinique', 'invoice'),
            id=appointment_id,
        )

        user = request.user
        if user.user_type == 'MANAGER':
            if appointment.clinique not in user.cliniques_administrees.all():
                return Response({'detail': "Accès refusé pour cette clinique."}, status=status.HTTP_403_FORBIDDEN)
        elif user.user_type == 'RECEPTIONIST':
            if appointment.clinique_id != getattr(user, 'clinique_id', None):
                return Response({'detail': "Accès refusé pour cette clinique."}, status=status.HTTP_403_FORBIDDEN)
        else:
            return Response({'detail': "Action réservée aux managers et réceptionnistes."}, status=status.HTTP_403_FORBIDDEN)

        receptionniste_instance = None
        if user.user_type == 'RECEPTIONIST':
            receptionniste_instance = Receptionniste.objects.filter(id=user.id).first()

        raw_amount = request.data.get('amount')
        try:
            if raw_amount is not None:
                amount = Decimal(str(raw_amount))
            else:
                default_fee = getattr(appointment.medecin, 'consultation_fee', None)
                amount = Decimal(str(default_fee)) if default_fee not in (None, '') else Decimal('0')
        except (InvalidOperation, TypeError, ValueError):
            return Response({'detail': "Montant invalide."}, status=status.HTTP_400_BAD_REQUEST)

        payment_method = (request.data.get('payment_method') or '').strip() or 'CASH'
        status_value = request.data.get('status') or 'PAYEE'
        description = request.data.get('description') or (
            f"Facture pour le rendez-vous du {appointment.date.strftime('%d/%m/%Y %H:%M')}"
        )

        invoice, created = Invoice.objects.get_or_create(
            appointment=appointment,
            defaults={
                'patient': appointment.patient,
                'issued_by': receptionniste_instance if receptionniste_instance else user,
                'montant_ht': amount,
                'status': status_value,
                'description': description,
            },
        )

        if not created:
            invoice.montant_ht = amount
            invoice.status = status_value
            invoice.description = description
            if receptionniste_instance:
                invoice.issued_by = receptionniste_instance

        invoice.montant_ttc = invoice.montant_ht * (Decimal('1') + (invoice.tva / Decimal('100')))

        if status_value == 'PAYEE' and invoice.status != 'PAYEE':
            invoice.status = 'PAYEE'
            invoice.date_emission = timezone.now().date()

        invoice.save()

        serializer = InvoiceSerializer(invoice, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)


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


