# billing/views.py - VERSION CORRIGÉE COMPLÈTE
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib import colors
from io import BytesIO
from decimal import Decimal, InvalidOperation
from datetime import datetime, timedelta
from django.db.models import Sum, Q, F, Value as V, Count, Case, When
from django.db.models.functions import Concat, TruncMonth, ExtractYear, ExtractMonth
from django.utils import timezone
import stripe
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.views import APIView
from rest_framework.response import Response
from django.conf import settings
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from django_filters import rest_framework as django_filters
import csv
from django.http import HttpResponse

# IMPORT DES MODÈLES
from .models import Invoice
from .serializers import (
    InvoiceListSerializer,
    InvoiceDetailSerializer,
    InvoiceCreateUpdateSerializer,
)
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum, Patient, User, Receptionniste
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import PermissionEnum, Patient, Receptionniste
from accounts.permissions import HasEnumPermission
from appointment.models import Appointment

from .models import Invoice

from .models import Invoice

# ==================== FILTRES PERSONNALISÉS AVANCÉS ====================
class InvoiceFilter(django_filters.FilterSet):
    date_from = django_filters.DateFilter(field_name='date_emission', lookup_expr='gte')
    date_to = django_filters.DateFilter(field_name='date_emission', lookup_expr='lte')
    amount_min = django_filters.NumberFilter(field_name='montant_ttc', lookup_expr='gte')
    amount_max = django_filters.NumberFilter(field_name='montant_ttc', lookup_expr='lte')
    payment_status = django_filters.ChoiceFilter(
        method='filter_payment_status',
        choices=[('PAID', 'Payé'), ('UNPAID', 'Impayé')]
    )
    patient_id = django_filters.NumberFilter(field_name='patient__id', lookup_expr='exact')
    
    class Meta:
        model = Invoice
        fields = {
            'status': ['exact'],
            'patient': ['exact'],
            'clinique': ['exact'],
            'date_emission': ['gte', 'lte', 'exact'],
            'montant_ttc': ['gte', 'lte'],
        }
    
    def filter_payment_status(self, queryset, name, value):
        if value == 'PAID':
            return queryset.filter(status='PAYEE')
        elif value == 'UNPAID':
            return queryset.exclude(status='PAYEE')
        return queryset

# ==================== LISTE DES FACTURES AVEC FILTRES AVANCÉS ====================
# ==================== LISTE DES FACTURES AVEC FILTRES AVANCÉS ====================
class InvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceListSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = InvoiceFilter
    search_fields = ['numero', 'patient__firstname', 'patient__lastname', 'description']
    ordering_fields = ['date_emission', 'montant_ttc', 'status', 'numero', 'date_echeance']
    ordering = ['-date_emission']

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

    def get_queryset(self):
        user = self.request.user
        qs = Invoice.objects.select_related('patient', 'clinique', 'issued_by').prefetch_related('items')

        # ✅ FILTRAGE PAR PATIENT - CORRECTION
        # Le paramètre peut arriver comme 'patient' ou 'patient_id' selon le frontend
        patient_param = self.request.query_params.get('patient')
        if not patient_param:
            patient_param = self.request.query_params.get('patient_id')
            
        if patient_param and patient_param.isdigit():
            qs = qs.filter(patient_id=int(patient_param))
            print(f"✅ Filtrage par patient_id: {patient_param}")  # Pour debug

        if user.user_type == 'MANAGER':
            qs = qs.filter(clinique__in=user.cliniques_administrees.all())
        elif hasattr(user, 'clinique') and user.clinique:
            qs = qs.filter(clinique=user.clinique)
        else:
            return Invoice.objects.none()

        period = self.request.query_params.get('period')
        now = timezone.now()
        
        if period == 'today':
            today = now.date()
            qs = qs.filter(date_emission__date=today)
        elif period == 'week':
            week_ago = now - timedelta(days=7)
            qs = qs.filter(date_emission__gte=week_ago)
        elif period == 'month':
            month_ago = now - timedelta(days=30)
            qs = qs.filter(date_emission__gte=month_ago)
        elif period == 'year':
            year_ago = now - timedelta(days=365)
            qs = qs.filter(date_emission__gte=year_ago)

        print(f"✅ Nombre de factures après filtrage: {qs.count()}")  # Pour debug
        return qs

# ==================== ALIAS POUR /api/invoices/list/ ====================
class InvoiceListAliasView(InvoiceListView):
    pass

# ==================== FACTURES EN RETARD ====================
class InvoiceOverdueView(generics.ListAPIView):
    serializer_class = InvoiceListSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]
    
    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

    def get_queryset(self):
        user = self.request.user
        now = timezone.now()
        
        qs = Invoice.objects.filter(
            Q(status='EMISE') & 
            Q(date_echeance__lt=now) & 
            ~Q(status='PAYEE')
        ).select_related('patient', 'clinique')
        
        if user.user_type == 'MANAGER':
            qs = qs.filter(clinique__in=user.cliniques_administrees.all())
        elif hasattr(user, 'clinique') and user.clinique:
            qs = qs.filter(clinique=user.clinique)
        else:
            return Invoice.objects.none()
            
        return qs.order_by('date_echeance')

# ==================== CRÉATION DE FACTURE ====================
class InvoiceCreateView(generics.CreateAPIView):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceCreateUpdateSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

# ==================== DÉTAIL / MODIF / SUPPR ====================
class InvoiceRetrieveView(generics.RetrieveAPIView):
    queryset = Invoice.objects.prefetch_related('items')
    serializer_class = InvoiceDetailSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]
    def get_required_permission_for_action(self): return PermissionEnum.MANAGE_BILLING.value

class InvoiceUpdateView(generics.UpdateAPIView):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceCreateUpdateSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]
    def get_required_permission_for_action(self): return PermissionEnum.MANAGE_BILLING.value

class InvoiceDeleteView(generics.DestroyAPIView):
    queryset = Invoice.objects.all()
    permission_classes = [IsAuthenticated, HasEnumPermission]
    def get_required_permission_for_action(self): return PermissionEnum.MANAGE_BILLING.value

# ==================== PAIEMENT DIRECT D'UN RENDEZ-VOUS ====================
class PayAppointmentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, appointment_id):
        appointment = get_object_or_404(
            Appointment.objects.select_related('patient', 'medecin', 'clinique'),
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

        status_value = request.data.get('status') or 'PAYEE'
        description = request.data.get('description') or (
            f"Facture pour le rendez-vous du {appointment.date.strftime('%d/%m/%Y %H:%M')}"
        )

        invoice, created = Invoice.objects.get_or_create(
            appointment=appointment,
            defaults={
                'patient': appointment.patient,
                'clinique': appointment.clinique,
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

        if status_value == 'PAYEE':
            invoice.status = 'PAYEE'
            invoice.date_emission = timezone.now()

        invoice.save()

        serializer = InvoiceDetailSerializer(invoice, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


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

# ==================== DASHBOARD FINANCIER AVANCÉ ====================
from django.db import models

class FinancialDashboardView(APIView):
    permission_classes = [IsAuthenticated, HasEnumPermission]
    
    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_FINANCIAL_REPORTS.value

    def get(self, request):
        user = request.user
        period = request.query_params.get('period', 'all')
        
        if user.user_type == 'MANAGER':
            cliniques = user.cliniques_administrees.all()
        elif hasattr(user, 'clinique') and user.clinique:
            cliniques = [user.clinique]
        else:
            cliniques = []
        
        if not cliniques:
            return self._empty_dashboard()
        
        invoices = Invoice.objects.filter(clinique__in=cliniques)
        now = timezone.now()
        
        if period == 'today':
            invoices = invoices.filter(date_emission__date=now.date())
        elif period == 'week':
            week_ago = now - timedelta(days=7)
            invoices = invoices.filter(date_emission__gte=week_ago)
        elif period == 'month':
            month_ago = now - timedelta(days=30)
            invoices = invoices.filter(date_emission__gte=month_ago)
        elif period == 'year':
            year_ago = now - timedelta(days=365)
            invoices = invoices.filter(date_emission__gte=year_ago)
        
        stats = invoices.aggregate(
            total_ttc=Sum('montant_ttc'),
            total_paye=Sum(
                Case(
                    When(status='PAYEE', then=F('montant_ttc')),
                    default=Decimal('0'),
                    output_field=models.DecimalField()
                )
            ),
            total_invoices=Count('id'),
            paid_invoices=Count('id', filter=Q(status='PAYEE'))
        )
        
        total_ttc = stats['total_ttc'] or Decimal('0')
        total_paye = stats['total_paye'] or Decimal('0')
        total_invoices = stats['total_invoices'] or 0
        paid_invoices = stats['paid_invoices'] or 0
        
        overdue_invoices = invoices.filter(
            status='EMISE',
            date_echeance__lt=now
        ).count()
        
        top_patients = list(
            invoices.exclude(patient__isnull=True)
            .values('patient__id')
            .annotate(
                patient_name=Concat('patient__firstname', V(' '), 'patient__lastname'),
                total=Sum('montant_ttc'),
                invoice_count=Count('id')
            )
            .order_by('-total')[:10]
            .values('patient__id', 'patient_name', 'total', 'invoice_count')
        )
        
        status_distribution = list(
            invoices.values('status')
            .annotate(
                count=Count('id'),
                total_amount=Sum('montant_ttc')
            )
            .order_by('-total_amount')
        )
        
        return Response({
            "period": period,
            "total_revenu": float(total_ttc),
            "total_paye": float(total_paye),
            "impaye": float(total_ttc - total_paye),
            "taux_recouvrement": round(float(total_paye / total_ttc * 100), 2) if total_ttc > 0 else 0,
            "nombre_factures": total_invoices,
            "factures_payees": paid_invoices,
            "factures_en_retard": overdue_invoices,
            "taux_paiement": round((paid_invoices / total_invoices * 100), 2) if total_invoices > 0 else 0,
            "top_patients": top_patients,
            "repartition_statut": status_distribution,
        })
    
    def _empty_dashboard(self):
        return Response({
            "period": "all",
            "total_revenu": 0,
            "total_paye": 0,
            "impaye": 0,
            "taux_recouvrement": 0,
            "nombre_factures": 0,
            "factures_payees": 0,
            "factures_en_retard": 0,
            "taux_paiement": 0,
            "top_patients": [],
            "repartition_statut": [],
        })

# ==================== STATISTIQUES MENSUELLES (12 MOIS) ====================
class MonthlyStatsView(APIView):
    permission_classes = [IsAuthenticated, HasEnumPermission]
    
    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_FINANCIAL_REPORTS.value

    def get(self, request):
        user = request.user
        
        if user.user_type == 'MANAGER':
            cliniques = user.cliniques_administrees.all()
        elif hasattr(user, 'clinique') and user.clinique:
            cliniques = [user.clinique]
        else:
            cliniques = []
        
        if not cliniques:
            return Response({"monthly_stats": []})
        
        end_date = timezone.now()
        start_date = end_date - timedelta(days=365)
        
        monthly_stats = (
            Invoice.objects
            .filter(
                clinique__in=cliniques,
                date_emission__gte=start_date,
                date_emission__lte=end_date
            )
            .annotate(
                month=TruncMonth('date_emission'),
                year=ExtractYear('date_emission')
            )
            .values('month', 'year')
            .annotate(
                total_revenue=Sum('montant_ttc'),
                paid_revenue=Sum(
                    Case(
                        When(status='PAYEE', then=F('montant_ttc')),
                        default=Decimal('0'),
                        output_field=models.DecimalField()
                    )
                ),
                invoice_count=Count('id'),
                paid_count=Count('id', filter=Q(status='PAYEE'))
            )
            .order_by('month')
        )
        
        formatted_stats = []
        for stat in monthly_stats:
            formatted_stats.append({
                "month": stat['month'].strftime("%Y-%m"),
                "year": stat['year'],
                "total_revenue": float(stat['total_revenue'] or 0),
                "paid_revenue": float(stat['paid_revenue'] or 0),
                "unpaid_revenue": float((stat['total_revenue'] or 0) - (stat['paid_revenue'] or 0)),
                "invoice_count": stat['invoice_count'],
                "paid_count": stat['paid_count'],
                "payment_rate": round(
                    (stat['paid_count'] / stat['invoice_count'] * 100) if stat['invoice_count'] > 0 else 0, 
                    2
                )
            })
        
        return Response({"monthly_stats": formatted_stats})

# ==================== STATS PAR PATIENT ====================
class PatientInvoiceStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, patient_id):
        patient = get_object_or_404(Patient, id=patient_id)

        if request.user.user_type == 'MANAGER':
            if patient.clinique not in request.user.cliniques_administrees.all():
                return Response({"detail": "Accès refusé"}, status=403)
        elif getattr(request.user, 'clinique', None) != patient.clinique:
            return Response({"detail": "Accès refusé"}, status=403)

        invoices = Invoice.objects.filter(patient=patient)
        total = invoices.aggregate(s=Sum('montant_ttc'))['s'] or Decimal('0')
        paid = invoices.filter(status='PAYEE').aggregate(s=Sum('montant_ttc'))['s'] or Decimal('0')

        return Response({
            "patient_id": patient.id,
            "patient_name": patient.get_full_name(),
            "total_depense": float(total),
            "total_paye": float(paid),
            "solde_impaye": float(total - paid),
            "factures_en_attente": invoices.exclude(status='PAYEE').count(),
            "nombre_factures": invoices.count(),
        })

# ==================== FACTURES PAR PATIENT ====================
class PatientInvoiceListView(generics.ListAPIView):
    """Liste des factures pour le patient connecté - VERSION CORRIGÉE"""
    serializer_class = InvoiceListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'patient'):
            return Invoice.objects.filter(
                patient=user.patient
            ).select_related('patient', 'clinique', 'issued_by').prefetch_related('items').order_by('-date_emission')
        return Invoice.objects.none()

    def list(self, request, *args, **kwargs):
        try:
            return super().list(request, *args, **kwargs)
        except Exception as e:
            print(f"Erreur dans PatientInvoiceListView: {str(e)}")
            return Response(
                {"detail": "Erreur lors du chargement des factures"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# ==================== EXPORT FACTURE ====================    
class InvoiceExportView(APIView):
    permission_classes = [IsAuthenticated, HasEnumPermission]
    
    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

    def get(self, request):
        user = request.user
        
        if user.user_type == 'MANAGER':
            invoices = Invoice.objects.filter(clinique__in=user.cliniques_administrees.all())
        elif hasattr(user, 'clinique') and user.clinique:
            invoices = Invoice.objects.filter(clinique=user.clinique)
        else:
            return HttpResponse(status=403)

        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="factures.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Numéro', 'Patient', 'Date Émission', 'Montant HT', 'TVA', 'Montant TTC', 'Statut', 'Description'])
        
        for invoice in invoices.select_related('patient'):
            writer.writerow([
                invoice.numero,
                f"{invoice.patient.firstname} {invoice.patient.lastname}",
                invoice.date_emission.strftime('%Y-%m-%d %H:%M'),
                str(invoice.montant_ht),
                str(invoice.tva),
                str(invoice.montant_ttc),
                invoice.status,
                invoice.description
            ])
        
        return response

# ==================== ENVOI VERS ESPACE PATIENT ====================
class SendToPatientPortalView(APIView):
    permission_classes = [IsAuthenticated, HasEnumPermission]
    
    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

    def post(self, request, pk):
        invoice = get_object_or_404(Invoice, pk=pk)
        
        # Vérifier que la facture peut être émise
        if invoice.status != 'BROUILLON':
            return Response({
                'detail': 'Seules les factures au statut BROUILLON peuvent être émises.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Mettre à jour le statut
        invoice.status = 'EMISE'
        
        # Définir une date d'échéance par défaut si non définie
        if not invoice.date_echeance:
            invoice.date_echeance = timezone.now() + timedelta(days=30)
        
        invoice.save()
        
        return Response({
            'detail': 'Facture émise avec succès et disponible dans l\'espace patient.',
            'invoice': InvoiceDetailSerializer(invoice, context={'request': request}).data
        })

# ==================== TÉLÉCHARGEMENT FACTURE ====================
# ==================== TÉLÉCHARGEMENT FACTURE ====================
# ==================== TÉLÉCHARGEMENT FACTURE ====================
class DownloadInvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            print(f"=== DÉBUT TÉLÉCHARGEMENT ===")
            print(f"User: {request.user.id}, Type: {request.user.user_type}")
            
            # Récupération simple
            invoice = get_object_or_404(Invoice, pk=pk)
            print(f"Facture: {invoice.numero}, Patient: {invoice.patient.id}")
            
            # ✅ PERMISSIONS CORRIGÉES
            if request.user.user_type == 'PATIENT':
                print("Vérification permissions patient...")
                if invoice.patient.id != request.user.id:
                    print("❌ Patient n'est pas propriétaire de la facture")
                    return Response(
                        {'detail': 'Accès non autorisé à cette facture.'},
                        status=status.HTTP_403_FORBIDDEN
                    )
                if invoice.status not in ['EMISE', 'PAYEE']:
                    print("❌ Facture pas encore disponible")
                    return Response(
                        {'detail': 'Cette facture n\'est pas encore disponible.'},
                        status=status.HTTP_403_FORBIDDEN
                    )
                print("✅ Permissions patient OK")
            
            # Réceptionniste : accès à sa clinique
            elif request.user.user_type == 'RECEPTIONIST':
                if hasattr(request.user, 'clinique') and request.user.clinique == invoice.clinique:
                    print("✅ Accès réceptionniste autorisé")
                else:
                    return Response(
                        {'detail': 'Accès non autorisé à cette clinique.'},
                        status=status.HTTP_403_FORBIDDEN
                    )
            
            # Manager : accès à ses cliniques  
            elif request.user.user_type == 'MANAGER':
                if invoice.clinique in request.user.cliniques_administrees.all():
                    print("✅ Accès manager autorisé")
                else:
                    return Response(
                        {'detail': 'Accès non autorisé à cette clinique.'},
                        status=status.HTTP_403_FORBIDDEN
                    )
            
            # Admin : accès complet
            elif request.user.is_staff or request.user.is_superuser:
                print("✅ Accès admin autorisé")
            
            else:
                return Response(
                    {'detail': 'Type d\'utilisateur non autorisé.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            # ✅ GÉNÉRATION PDF PROFESSIONNEL
            print("Génération PDF professionnel...")
            buffer = BytesIO()
            
            # Utiliser SimpleDocTemplate pour un design professionnel
            doc = SimpleDocTemplate(
                buffer, 
                pagesize=A4,
                rightMargin=20*mm,
                leftMargin=20*mm,
                topMargin=20*mm, 
                bottomMargin=20*mm
            )
            
            # Styles professionnels
            styles = getSampleStyleSheet()
            
            # Styles personnalisés
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=16,
                textColor=colors.HexColor('#2E5BFF'),
                spaceAfter=30,
                alignment=1  # Centré
            )
            
            header_style = ParagraphStyle(
                'CustomHeader',
                parent=styles['Heading2'],
                fontSize=12,
                textColor=colors.HexColor('#1A3D7C'),
                spaceAfter=12
            )
            
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#333333'),
                spaceAfter=6
            )
            
            # Contenu de la facture
            story = []
            
            # === EN-TÊTE PROFESSIONNELLE ===
            # ✅ CORRECTION : Utiliser les VRAIES données de la clinique
            clinique = invoice.clinique
            telephone = clinique.phone if clinique.phone else "Non spécifié"
            email = clinique.email if clinique.email else "contact@clinique.com"
            adresse = clinique.address if clinique.address else "Adresse non spécifiée"
            
            header_data = [
                [Paragraph(f"<b>{clinique.name}</b>", title_style), 
                 Paragraph("FACTURE", title_style)],
                [Paragraph("Votre partenaire santé", normal_style),
                 Paragraph(f"<b>N° {invoice.numero}</b>", normal_style)],
                [Paragraph(f"Tél: {telephone}", normal_style),
                 Paragraph(f"Date: {invoice.date_emission.strftime('%d/%m/%Y')}", normal_style)],
                [Paragraph(f"Email: {email}", normal_style),
                 Paragraph(f"Échéance: {invoice.date_echeance.strftime('%d/%m/%Y') if invoice.date_echeance else 'Non spécifiée'}", normal_style)],
                [Paragraph(f"Adresse: {adresse}", normal_style), ""]
            ]
            
            header_table = Table(header_data, colWidths=[doc.width/2]*2)
            header_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LINEBELOW', (0, 0), (0, 0), 1, colors.HexColor('#2E5BFF')),
                ('LINEBELOW', (1, 0), (1, 0), 1, colors.HexColor('#2E5BFF')),
                ('SPAN', (0, 4), (-1, 4)),  # Fusionner pour l'adresse
            ]))
            
            story.append(header_table)
            story.append(Spacer(1, 20))
            
            # === INFORMATIONS PATIENT ===
            story.append(Paragraph("INFORMATIONS PATIENT", header_style))
            
            # ✅ CORRECTION : Récupérer le téléphone du patient si disponible
            patient_telephone = getattr(invoice.patient, 'telephone', None) or getattr(invoice.patient, 'phone', None) or "Non spécifié"
            
            patient_info = [
                ["Nom:", f"{invoice.patient.firstname} {invoice.patient.lastname}"],
                ["Email:", invoice.patient.email or "Non spécifié"],
                ["Téléphone:", patient_telephone],
                ["ID Patient:", str(invoice.patient.id)]
            ]
            
            patient_table = Table(patient_info, colWidths=[60, 200])
            patient_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F8F9FA')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#E0E0E0')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E0E0E0')),
                ('PADDING', (0, 0), (-1, -1), 6),
            ]))
            
            story.append(patient_table)
            story.append(Spacer(1, 15))
            
            # === DESCRIPTION ===
            if invoice.description:
                story.append(Paragraph("DESCRIPTION", header_style))
                story.append(Paragraph(invoice.description, normal_style))
                story.append(Spacer(1, 15))
            
            # === TABLEAU DES PRESTATIONS ===
            story.append(Paragraph("DÉTAIL DES PRESTATIONS", header_style))
            
            # En-tête du tableau
            prestation_header = ['Description', 'Quantité', 'Prix Unitaire HT', 'Montant HT']
            prestation_data = [prestation_header]
            
            # Données des items
            if hasattr(invoice, 'items') and invoice.items.exists():
                for item in invoice.items.all():
                    prestation_data.append([
                        item.description,
                        str(item.quantite),
                        f"{item.prix_unitaire_ht:.2f} €",
                        f"{(item.quantite * item.prix_unitaire_ht):.2f} €"
                    ])
            else:
                # Item par défaut
                prestation_data.append([
                    "Consultation médicale",
                    "1",
                    f"{invoice.montant_ht:.2f} €",
                    f"{invoice.montant_ht:.2f} €"
                ])
            
            prestation_table = Table(prestation_data, colWidths=[200, 60, 80, 80])
            prestation_table.setStyle(TableStyle([
                # En-tête
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E5BFF')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                
                # Corps du tableau
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                
                # Bordures
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#2E5BFF')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E0E0E0')),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8F9FA')),
                
                # Alternance des couleurs
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F0F4FF')]),
                
                # Padding
                ('PADDING', (0, 0), (-1, -1), 6),
            ]))
            
            story.append(prestation_table)
            story.append(Spacer(1, 20))
            
            # === TOTAUX - VERSION CORRIGÉE ===
            tva_montant = invoice.montant_ttc - invoice.montant_ht

            # ✅ CORRECTION : Texte simple sans balises HTML
            total_data = [
                ["Sous-total HT:", f"{invoice.montant_ht:.2f} €"],
                [f"TVA ({invoice.tva}%):", f"{tva_montant:.2f} €"],
                ["TOTAL TTC:", f"{invoice.montant_ttc:.2f} €"]  # Texte simple
            ]
            
            total_table = Table(total_data, colWidths=[200, 100])
            total_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (0, 1), 'Helvetica'),
                ('FONTNAME', (1, 0), (1, 1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
                
                # ✅ CORRECTION : Dernière ligne en gras via le style
                ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'),
                ('BACKGROUND', (0, 2), (-1, 2), colors.HexColor('#2E5BFF')),
                ('TEXTCOLOR', (0, 2), (-1, 2), colors.white),
                ('FONTSIZE', (0, 2), (-1, 2), 11),
                
                # Bordures
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#2E5BFF')),
                ('PADDING', (0, 0), (-1, -1), 8),
            ]))
            
            story.append(total_table)
            story.append(Spacer(1, 25))
            
            # === STATUT ET MENTIONS ===
            status_color = {
                'PAYEE': '#10B981',
                'EMISE': '#F59E0B', 
                'BROUILLON': '#6B7280',
                'ANNULEE': '#EF4444'
            }.get(invoice.status, '#000000')
            
            status_text = f"STATUT: <b><font color='{status_color}'>{invoice.get_status_display()}</font></b>"
            story.append(Paragraph(status_text, normal_style))
            
            # Mentions légales
            story.append(Spacer(1, 15))
            mentions = [
                "Facture établie électroniquement - Valable sans signature",
                f"En cas de question, contactez le secrétariat au {telephone}",
                f"Facture générée le {timezone.now().strftime('%d/%m/%Y à %H:%M')}",
                "Conserver ce document pendant 10 ans conformément à la réglementation"
            ]
            
            for mention in mentions:
                story.append(Paragraph(f"<i>{mention}</i>", 
                    ParagraphStyle('Mention', parent=normal_style, fontSize=8, textColor=colors.gray)))
            
            # Génération du PDF
            doc.build(story)
            pdf_data = buffer.getvalue()
            buffer.close()
            
            print(f"✅ PDF professionnel généré - {len(pdf_data)} bytes")

            # ✅ RÉPONSE AVEC HEADERS CORS COMPLETS
            response = HttpResponse(pdf_data, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="facture-{invoice.numero}.pdf"'
            response['Content-Length'] = len(pdf_data)
            
            # Headers CORS critiques
            response['Access-Control-Allow-Origin'] = 'http://localhost:3000'
            response['Access-Control-Allow-Credentials'] = 'true'
            response['Access-Control-Allow-Headers'] = 'Authorization, Content-Type, X-Requested-With'
            response['Access-Control-Allow-Methods'] = 'GET, OPTIONS, POST, PUT, DELETE'
            response['Access-Control-Expose-Headers'] = 'Content-Disposition'
            
            print("✅ Réponse PDF prête avec headers CORS")
            return response

        except Exception as e:
            print(f"❌ ERREUR CRITIQUE: {str(e)}")
            import traceback
            print("TRACEBACK:")
            traceback.print_exc()
            
            return Response(
                {'detail': f'Erreur serveur: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def options(self, request, pk):
        """Gérer les requêtes OPTIONS pour CORS"""
        response = Response()
        response['Access-Control-Allow-Origin'] = 'http://localhost:3000'
        response['Access-Control-Allow-Credentials'] = 'true'
        response['Access-Control-Allow-Headers'] = 'Authorization, Content-Type, X-Requested-With'
        response['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
        response['Access-Control-Max-Age'] = '86400'
        return response
# ==================== VUE DE COMPATIBILITÉ PATIENT ====================
class PatientInvoicesCompatibilityView(generics.ListAPIView):
    """Vue de compatibilité pour /api/patient/invoices/ - MÊME QUE PatientInvoiceListView"""
    serializer_class = InvoiceListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        print(f"🔍 PatientInvoicesCompatibilityView - User: {user.id}, Type: {user.user_type}")
        
        if hasattr(user, 'patient'):
            print(f"✅ Patient trouvé: {user.patient.id}")
            invoices = Invoice.objects.filter(
                patient=user.patient
            ).select_related('patient', 'clinique', 'issued_by').prefetch_related('items').order_by('-date_emission')
            print(f"📄 Factures trouvées: {invoices.count()}")
            return invoices
        else:
            print("❌ Utilisateur n'est pas un patient")
            return Invoice.objects.none()

    def list(self, request, *args, **kwargs):
        try:
            print("🔄 PatientInvoicesCompatibilityView.list() - Début")
            response = super().list(request, *args, **kwargs)
            print("✅ PatientInvoicesCompatibilityView - Succès")
            return response
        except Exception as e:
            print(f"❌ ERREUR PatientInvoicesCompatibilityView: {str(e)}")
            import traceback
            print(f"TRACEBACK: {traceback.format_exc()}")
            return Response(
                {"detail": "Erreur lors du chargement des factures"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )    
        
    # ==================== FACTURES PAR PATIENT SPÉCIFIQUE ====================
class PatientSpecificInvoicesView(generics.ListAPIView):
    """
    Vue SPÉCIFIQUE pour récupérer les factures d'un patient particulier.
    Compatible avec votre code existant.
    """
    serializer_class = InvoiceListSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]
    
    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value
    
    def get_queryset(self):
        user = self.request.user
        patient_id = self.kwargs.get('patient_id')  # Récupéré de l'URL
        
        # Construire le queryset de base
        qs = Invoice.objects.select_related('patient', 'clinique', 'issued_by').prefetch_related('items')
        
        # Filtrer par patient
        qs = qs.filter(patient_id=patient_id)
        
        # Appliquer les permissions de clinique (comme dans InvoiceListView)
        if user.user_type == 'MANAGER':
            qs = qs.filter(clinique__in=user.cliniques_administrees.all())
        elif hasattr(user, 'clinique') and user.clinique:
            qs = qs.filter(clinique=user.clinique)
        else:
            return Invoice.objects.none()
        
        # Trier par date d'émission décroissante
        return qs.order_by('-date_emission')

# ==================== FACTURES PAR PATIENT (ENDPOINT SIMPLE) ====================
class SimplePatientInvoicesView(generics.ListAPIView):
    """
    Version SIMPLIFIÉE pour récupérer les factures d'un patient
    Utilise l'ID du patient dans l'URL
    """
    serializer_class = InvoiceListSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        patient_id = self.kwargs.get('patient_id')
        
        if not patient_id:
            return Invoice.objects.none()
        
        # Vérifier les permissions
        if user.user_type == 'MANAGER':
            # Manager peut voir toutes les factures de ses cliniques
            return Invoice.objects.filter(
                patient_id=patient_id,
                clinique__in=user.cliniques_administrees.all()
            ).select_related('patient', 'clinique').order_by('-date_emission')
            
        elif user.user_type == 'RECEPTIONIST':
            # Réceptionniste peut voir les factures de sa clinique
            if hasattr(user, 'clinique') and user.clinique:
                return Invoice.objects.filter(
                    patient_id=patient_id,
                    clinique=user.clinique
                ).select_related('patient', 'clinique').order_by('-date_emission')
        
        return Invoice.objects.none()    