# billing/middleware.py - CRÉEZ CE FICHIER
from django.http import HttpResponsePermanentRedirect
from django.urls import reverse

class PatientInvoicesRedirectMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Vérifie si c'est l'URL problématique
        if request.path == '/api/patient/invoices/' and request.method == 'GET':
            print(f"🔀 Middleware: Redirection de {request.path} vers /api/invoices/patient/compatibility/invoices/")
            # Redirige vers la vue corrigée
            return HttpResponsePermanentRedirect('/api/invoices/patient/compatibility/invoices/')
        
        response = self.get_response(request)
        return response