"""
ASGI config for chatSystem project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""
import os
from channels.routing import ProtocolTypeRouter , URLRouter
from django.core.asgi import get_asgi_application 

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'chatSystem.settings')

django_asgi_app = get_asgi_application()
from chat.routing import websocket_urlpatterns
from channels.routing import ProtocolTypeRouter , URLRouter
from chat.middleware import JWTAuthMiddleware 
application = ProtocolTypeRouter({
    "http":django_asgi_app,
    "websocket": JWTAuthMiddleware(
        URLRouter(websocket_urlpatterns)
    ),
})


