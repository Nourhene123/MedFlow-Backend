from django.db.models import Sum, Count, Q, Avg
from django.utils import timezone
from datetime import datetime, timedelta
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import Invoice, InvoiceItem, Facture
from .serializers import (
    InvoiceSerializer, InvoiceCreateSerializer, 
    InvoiceItemSerializer, InvoiceSummarySerializer,
    FactureSerializer
)
from accounts.permissions import HasEnumPermission
from accounts.models import PermissionEnum, Receptionniste, Patient

# === VUES POUR VOTRE URLS.PY ACTUEL ===
class InvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_queryset(self):
        user = self.request.user
        queryset = Invoice.objects.select_related(
            'patient', 'clinique', 'issued_by'
        ).prefetch_related('items')
        
        if user.user_type == 'RECEPTIONIST':
            try:
                recep = Receptionniste.objects.get(user_ptr=user)
                if recep.clinique:
                    queryset = queryset.filter(clinique=recep.clinique)
            except Receptionniste.DoesNotExist:
                return Invoice.objects.none()
        elif user.user_type == 'MANAGER':
            queryset = queryset.filter(clinique__in=user.cliniques_administrees.all())
        
        # Filtres
        status_filter = self.request.query_params.get('status')
        patient_id = self.request.query_params.get('patient_id')
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        if patient_id:
            queryset = queryset.filter(patient_id=patient_id)
        if date_from:
            queryset = queryset.filter(date_emission__gte=date_from)  # CORRIGÉ: date_emission
        if date_to:
            queryset = queryset.filter(date_emission__lte=date_to)    # CORRIGÉ: date_emission
            
        return queryset.order_by('-date_emission', '-created_at')

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_FINANCIAL_REPORTS.value

class InvoiceCreateView(generics.CreateAPIView):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceCreateSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

    def perform_create(self, serializer):
        recep = get_object_or_404(Receptionniste, user_ptr=self.request.user)
        serializer.save(issued_by=recep)

class InvoiceRetrieveView(generics.RetrieveAPIView):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_FINANCIAL_REPORTS.value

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

class PatientInvoiceListView(generics.ListAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_queryset(self):
        patient_id = self.kwargs['patient_id']
        patient = get_object_or_404(Patient, id=patient_id)
        
        user = self.request.user
        if user.user_type == 'RECEPTIONIST':
            recep = get_object_or_404(Receptionniste, user_ptr=user)
            if patient.clinique != recep.clinique:
                return Invoice.objects.none()
        elif user.user_type == 'MANAGER':
            if patient.clinique not in user.cliniques_administrees.all():
                return Invoice.objects.none()
        
        return Invoice.objects.filter(patient=patient).order_by('-date_emission')  # CORRIGÉ: date_emission

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_FINANCIAL_REPORTS.value

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        
        # Statistiques du patient
        total_invoices = queryset.count()
        total_amount = queryset.aggregate(total=Sum('montant_ttc'))['total'] or 0  # CORRIGÉ: montant_ttc
        paid_amount = queryset.filter(status='PAYEE').aggregate(total=Sum('montant_ttc'))['total'] or 0  # CORRIGÉ: PAYEE + montant_ttc
        overdue_invoices = queryset.filter(status='EMISE', date_echeance__lt=timezone.now().date()).count()  # CORRIGÉ: EMISE + date_echeance
        
        # Pagination
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response({
                'statistics': {
                    'total_invoices': total_invoices,
                    'total_amount': float(total_amount),
                    'paid_amount': float(paid_amount),
                    'overdue_invoices': overdue_invoices,
                    'outstanding_balance': float(total_amount - paid_amount),
                },
                'invoices': serializer.data
            })
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'statistics': {
                'total_invoices': total_invoices,
                'total_amount': float(total_amount),
                'paid_amount': float(paid_amount),
                'overdue_invoices': overdue_invoices,
                'outstanding_balance': float(total_amount - paid_amount),
            },
            'invoices': serializer.data
        })

class FinancialDashboardView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.VIEW_FINANCIAL_REPORTS.value

    def get(self, request):
        user = request.user
        base_queryset = Invoice.objects.all()
        
        if user.user_type == 'RECEPTIONIST':
            recep = get_object_or_404(Receptionniste, user_ptr=user)
            if recep.clinique:
                base_queryset = base_queryset.filter(clinique=recep.clinique)
        elif user.user_type == 'MANAGER':
            base_queryset = base_queryset.filter(clinique__in=user.cliniques_administrees.all())
        
        today = timezone.now().date()
        month_start = today.replace(day=1)
        year_start = today.replace(month=1, day=1)
        
        # Calculs pour différentes périodes
        periods = {
            'today': (today, today),
            'this_week': (today - timedelta(days=today.weekday()), today),
            'this_month': (month_start, today),
            'this_year': (year_start, today),
        }
        
        dashboard_data = {}
        
        for period_name, (start_date, end_date) in periods.items():
            period_queryset = base_queryset.filter(
                date_emission__range=[start_date, end_date]  # CORRIGÉ: date_emission
            )
            
            total_invoices = period_queryset.count()
            total_amount = period_queryset.aggregate(total=Sum('montant_ttc'))['total'] or 0  # CORRIGÉ: montant_ttc
            paid_amount = period_queryset.filter(status='PAYEE').aggregate(total=Sum('montant_ttc'))['total'] or 0  # CORRIGÉ: PAYEE
            overdue_amount = period_queryset.filter(
                status='EMISE',  # CORRIGÉ: EMISE
                date_echeance__lt=today  # CORRIGÉ: date_echeance
            ).aggregate(total=Sum('montant_ttc'))['total'] or 0
            
            dashboard_data[period_name] = {
                'total_invoices': total_invoices,
                'total_amount': float(total_amount),
                'paid_amount': float(paid_amount),
                'overdue_amount': float(overdue_amount),
                'outstanding_amount': float(total_amount - paid_amount),
                'collection_rate': (float(paid_amount) / float(total_amount) * 100) if total_amount > 0 else 0,
            }
        
        # Top patients (par montant total)
        top_patients = base_queryset.filter(
            date_emission__year=today.year  # CORRIGÉ: date_emission
        ).values(
            'patient__id', 'patient__firstname', 'patient__lastname'
        ).annotate(
            total_spent=Sum('montant_ttc'),  # CORRIGÉ: montant_ttc
            invoice_count=Count('id')
        ).order_by('-total_spent')[:10]
        
        # Évolution mensuelle (12 derniers mois)
        monthly_evolution = []
        for i in range(11, -1, -1):
            month_date = today - timedelta(days=30*i)
            month_start = month_date.replace(day=1)
            if month_date.month == 12:
                month_end = month_date.replace(year=month_date.year+1, month=1, day=1)
            else:
                month_end = month_date.replace(month=month_date.month+1, day=1)
            
            month_data = base_queryset.filter(
                date_emission__range=[month_start, month_end]  # CORRIGÉ: date_emission
            ).aggregate(
                total_amount=Sum('montant_ttc'),  # CORRIGÉ: montant_ttc
                paid_amount=Sum('montant_ttc', filter=Q(status='PAYEE'))  # CORRIGÉ: PAYEE
            )
            
            monthly_evolution.append({
                'month': month_start.strftime('%Y-%m'),
                'month_name': month_start.strftime('%B %Y'),
                'total_amount': float(month_data['total_amount'] or 0),
                'paid_amount': float(month_data['paid_amount'] or 0),
            })
        
        return Response({
            'period_summary': dashboard_data,
            'top_patients': list(top_patients),
            'monthly_evolution': monthly_evolution,
            'summary': {
                'total_invoices_all_time': base_queryset.count(),
                'total_revenue_all_time': float(base_queryset.aggregate(total=Sum('montant_ttc'))['total'] or 0),
                'average_invoice_amount': float(base_queryset.aggregate(avg=Avg('montant_ttc'))['avg'] or 0),
                'overdue_invoices_count': base_queryset.filter(status='EMISE', date_echeance__lt=today).count(),
            }
        })

# Action pour marquer une facture comme payée
class MarkInvoicePaidView(generics.UpdateAPIView):
    queryset = Invoice.objects.all()
    permission_classes = [IsAuthenticated, HasEnumPermission]

    def get_required_permission_for_action(self):
        return PermissionEnum.MANAGE_BILLING.value

    def patch(self, request, *args, **kwargs):
        invoice = self.get_object()
        payment_method = request.data.get('payment_method')
        payment_date = request.data.get('payment_date', timezone.now().date())
        
        if not payment_method:
            return Response(
                {'error': 'La méthode de paiement est requise'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        invoice.status = 'PAYEE'  # CORRIGÉ: PAYEE
        invoice.payment_method = payment_method
        invoice.payment_date = payment_date
        invoice.save()
        
        serializer = InvoiceSerializer(invoice)
        return Response(serializer.data)