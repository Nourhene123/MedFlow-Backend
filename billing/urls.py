from django.urls import path
from .views import (
    InvoiceListView,
    InvoiceCreateView,
    InvoiceRetrieveView,
    InvoiceUpdateView,
    InvoiceDeleteView,
    PatientInvoiceListView,
    PayAppointmentView,
    AppointmentPaymentIntentView,
    StripeWebhookView,
)

urlpatterns = [
    
    path('list/', InvoiceListView.as_view(), name='list_invoices'),
    path('create/', InvoiceCreateView.as_view(), name='create_invoice'),
    path('<int:pk>/', InvoiceRetrieveView.as_view(), name='retrieve_invoice'),
    path('<int:pk>/update/', InvoiceUpdateView.as_view(), name='update_invoice'),
    path('<int:pk>/delete/', InvoiceDeleteView.as_view(), name='delete_invoice'),
    path('patient/<int:patient_id>/', PatientInvoiceListView.as_view(), name='patient_invoices'),
    path('appointments/<int:appointment_id>/pay/', PayAppointmentView.as_view(), name='pay_appointment'),
    path('appointments/<int:appointment_id>/payment-intent/', AppointmentPaymentIntentView.as_view(), name='appointment_payment_intent'),
    path('stripe/webhook/', StripeWebhookView.as_view(), name='stripe_webhook'),
]