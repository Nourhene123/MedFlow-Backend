from decimal import Decimal, InvalidOperation

import stripe
from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import PermissionEnum, Patient, Receptionniste
from accounts.permissions import HasEnumPermission
from appointment.models import Appointment

from .models import Invoice
from .serializers import InvoiceSerializer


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


class AppointmentPaymentIntentView(APIView):
    """
    Generate a Stripe PaymentIntent for a given appointment so the patient can pay online.
    Supports both full and half (50%) payments.
    """
    DEFAULT_CONSULTATION_FEE = Decimal('50.00')
    permission_classes = [IsAuthenticated]

    def post(self, request, appointment_id: int):
        if not settings.STRIPE_SECRET_KEY:
            return Response(
                {'detail': 'Stripe is not configured on the server.'},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        appointment = get_object_or_404(
            Appointment.objects.select_related('patient', 'medecin', 'clinique', 'invoice'),
            id=appointment_id,
        )

        user = request.user

        if user.user_type == 'PATIENT':
            if appointment.patient_id != user.id:
                return Response({'detail': 'Accès refusé.'}, status=status.HTTP_403_FORBIDDEN)
        elif user.user_type == 'RECEPTIONIST':
            if appointment.clinique_id != getattr(user, 'clinique_id', None):
                return Response({'detail': 'Accès refusé.'}, status=status.HTTP_403_FORBIDDEN)
        elif user.user_type == 'MANAGER':
            if appointment.clinique not in user.cliniques_administrees.all():
                return Response({'detail': 'Accès refusé.'}, status=status.HTTP_403_FORBIDDEN)
        else:
            return Response({'detail': 'Rôle non autorisé.'}, status=status.HTTP_403_FORBIDDEN)

        # Get payment type from request (default to 'full' if not specified)
        payment_type = request.data.get('payment_type', 'full').upper()
        if payment_type not in ['FULL', 'HALF']:
            return Response(
                {'detail': "Le type de paiement doit être 'full' ou 'half'."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get the consultation fee with proper error handling
        try:
            default_fee = getattr(appointment.medecin, 'consultation_fee', None)
            
            # Convert to Decimal with proper handling of different input types
            if default_fee is None or default_fee == '':
                amount_decimal = self.DEFAULT_CONSULTATION_FEE
                logger.warning(
                    f"Using default consultation fee for appointment {appointment_id}. "
                    f"Doctor {appointment.medecin_id} has no consultation fee set."
                )
            else:
                try:
                    amount_decimal = Decimal(str(default_fee))
                    if amount_decimal <= 0:
                        raise ValueError("Consultation fee must be positive")
                    
                    # If it's a half payment, calculate half the amount
                    if payment_type == 'HALF':
                        amount_decimal = amount_decimal / 2
                        
                except (InvalidOperation, ValueError) as e:
                    logger.warning(
                        f"Invalid consultation fee '{default_fee}' for doctor {appointment.medecin_id}. "
                        f"Using default fee. Error: {str(e)}"
                    )
                    amount_decimal = self.DEFAULT_CONSULTATION_FEE
                    
        except Exception as e:
            logger.error(
                f"Error getting consultation fee for appointment {appointment_id}: {str(e)}. "
                "Using default fee."
            )
            amount_decimal = self.DEFAULT_CONSULTATION_FEE

        # Create invoice description based on payment type
        payment_description = (
            f"Consultation avec Dr {appointment.medecin.get_full_name()} "
            f"({'Acompte 50%' if payment_type == 'HALF' else 'Paiement complet'})"
        )
        
        invoice_defaults = {
            'patient': appointment.patient,
            'issued_by': user,
            'montant_ht': amount_decimal,
            'status': 'PENDING',
            'description': payment_description,
            'payment_type': payment_type,
            'clinique': appointment.clinique,
        }

        invoice, _ = Invoice.objects.get_or_create(
            appointment=appointment,
            defaults=invoice_defaults,
        )

        # Update invoice with latest data
        update_fields = ['montant_ht', 'status', 'montant_ttc', 'updated_at', 'payment_type', 'description']
        for field, value in invoice_defaults.items():
            if hasattr(invoice, field) and getattr(invoice, field) != value:
                setattr(invoice, field, value)
                if field not in update_fields:
                    update_fields.append(field)
        
        invoice.save(update_fields=update_fields)

        stripe.api_key = settings.STRIPE_SECRET_KEY
        currency = getattr(settings, 'STRIPE_CURRENCY', 'eur')

        try:
            intent = stripe.PaymentIntent.create(
                amount=int(amount_decimal * 100),
                currency=currency,
                metadata={
                    'invoice_id': str(invoice.id),
                    'appointment_id': str(appointment.id),
                    'patient_id': str(appointment.patient_id),
                    'clinique_id': str(appointment.clinique_id),
                },
                automatic_payment_methods={'enabled': True},
            )
        except stripe.error.StripeError as exc:
            return Response(
                {'detail': f"Stripe: {exc.user_message or str(exc)}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # Update the invoice with the payment intent ID
        invoice.stripe_payment_intent_id = intent.get('id')
        
        # Set the invoice status to PAID since we're using PaymentIntent with automatic confirmation
        # This assumes the payment is immediately captured
        invoice.set_status('PAID')
       # Save the invoice with updated fields
        invoice.save(update_fields=['stripe_payment_intent_id', 'status', 'date_emission', 'updated_at'])
        
        # If this is an appointment, update its status if needed
        if hasattr(invoice, 'appointment') and invoice.appointment:
            appointment = invoice.appointment
            if appointment.status != 'TERMINE':
                appointment.status = 'TERMINE'
                appointment.save(update_fields=['status', 'updated_at'])

        return Response(
            {
                'client_secret': intent.get('client_secret'),
                'invoice_id': invoice.id,
                'amount': str(amount_decimal),
                'currency': currency,
                'payment_type': payment_type,
                'is_partial': payment_type == 'HALF',
                'remaining_balance': str(invoice.get_remaining_balance()) if hasattr(invoice, 'get_remaining_balance') else '0.00',
                'invoice_status': invoice.status,
            },
            status=status.HTTP_201_CREATED,
        )


class StripeWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        if not settings.STRIPE_WEBHOOK_SECRET or not settings.STRIPE_SECRET_KEY:
            return Response(status=status.HTTP_503_SERVICE_UNAVAILABLE)

        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')

        try:
            event = stripe.Webhook.construct_event(
                payload=payload,
                sig_header=sig_header,
                secret=settings.STRIPE_WEBHOOK_SECRET,
            )
        except ValueError:
            return Response(status=status.HTTP_400_BAD_REQUEST)
        except stripe.error.SignatureVerificationError:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        event_type = event.get('type')
        data_object = event.get('data', {}).get('object', {})

        if event_type in {'payment_intent.succeeded', 'payment_intent.payment_failed'}:
            intent_id = data_object.get('id')
            if not intent_id:
                return Response(status=status.HTTP_200_OK)

            invoice = Invoice.objects.filter(stripe_payment_intent_id=intent_id).select_related('appointment').first()
            if not invoice:
                return Response(status=status.HTTP_200_OK)

            if event_type == 'payment_intent.succeeded':
                invoice.status = 'PAID'
                invoice.date_emission = timezone.now()
            else:
                invoice.status = 'FAILED'

            invoice.save(update_fields=['status', 'date_emission', 'updated_at'])

        return Response(status=status.HTTP_200_OK)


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


