# billing/urls.py - AJOUTEZ CETTE LIGNE
from django.urls import path
from .views import (
    InvoiceListView, InvoiceListAliasView, InvoiceCreateView,
    InvoiceRetrieveView, InvoiceUpdateView, InvoiceDeleteView,
    PatientInvoiceListView, PayAppointmentView,
    FinancialDashboardView, PatientInvoiceStatsView,
    InvoiceOverdueView, MonthlyStatsView, InvoiceExportView, 
    SendToPatientPortalView, DownloadInvoiceView,PatientInvoicesCompatibilityView,
    AppointmentPaymentIntentView,
    StripeWebhookView, PatientSpecificInvoicesView, SimplePatientInvoicesView,
)

urlpatterns = [
    # CRUD Factures
    path('', InvoiceListView.as_view(), name='invoice-list'),
    path('list/', InvoiceListAliasView.as_view(), name='invoice-list-alias'),
    path('create/', InvoiceCreateView.as_view(), name='invoice-create'),
    path('<int:pk>/', InvoiceRetrieveView.as_view(), name='invoice-detail'),
    path('<int:pk>/update/', InvoiceUpdateView.as_view(), name='invoice-update'),
    path('<int:pk>/delete/', InvoiceDeleteView.as_view(), name='invoice-delete'),
    
    # Gestion Patients
    path('patient/<int:patient_id>/', PatientInvoiceListView.as_view(), name='patient-invoices'),
    path('patient/<int:patient_id>/stats/', PatientInvoiceStatsView.as_view(), name='patient-stats'),
    
    # ✅ CORRECTION : AJOUTEZ CETTE URL
    path('patient/invoices/', PatientInvoiceListView.as_view(), name='patient-invoices-fixed'),
    
    # Tableau de bord & Statistiques
    path('dashboard/', FinancialDashboardView.as_view(), name='financial-dashboard'),
    path('overdue/', InvoiceOverdueView.as_view(), name='invoice-overdue'),
    path('stats/monthly/', MonthlyStatsView.as_view(), name='monthly-stats'),

    # Paiement RDV
    path('appointments/<int:appointment_id>/pay/', PayAppointmentView.as_view(), name='pay-appointment'),
    
    # Export CSV des factures
    path('export/', InvoiceExportView.as_view(), name='invoice-export'),
     
    # URLs POUR L'ESPACE PATIENT
    path('<int:pk>/send-to-patient/', SendToPatientPortalView.as_view(), name='send-to-patient'),
    path('patient-invoices/', PatientInvoiceListView.as_view(), name='patient-invoices'),
    path('<int:pk>/download/', DownloadInvoiceView.as_view(), name='download-invoice'),
    path('patient/compatibility/invoices/', PatientInvoicesCompatibilityView.as_view(), name='patient-invoices-compatibility'),
    path('appointments/<int:appointment_id>/payment-intent/', AppointmentPaymentIntentView.as_view(), name='appointment_payment_intent'),
    path('stripe/webhook/', StripeWebhookView.as_view(), name='stripe_webhook'),
    path('patient/<int:patient_id>/invoices/', PatientSpecificInvoicesView.as_view(), name='patient-invoices'),
    path('patient/<int:patient_id>/invoices/simple/', SimplePatientInvoicesView.as_view(), name='patient-invoices-simple'),
]