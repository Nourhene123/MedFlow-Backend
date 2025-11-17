# medflow/asgi.py
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
import appointment.routing

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'medflow.settings')

application = ProtocolTypeRouter({
    'http': get_asgi_application(),
    'websocket': AuthMiddlewareStack(
        URLRouter(
            appointment.routing.websocket_urlpatterns
        )
    ),
})