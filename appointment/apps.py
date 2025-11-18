from django.apps import AppConfig

class AppointmentConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'appointment'

    def ready(self):
        import appointment.signals  # ← CETTE LIGNE CHARGE LES SIGNALS et refrech atomoatic doctor dashboard 
        print(" Signals de appointment chargés !") 