from urllib.parse import parse_qs
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import (InvalidToken , TokenError ,)

class JWTAuthMiddleware:
    def __init__(self , app):
        self.app = app
    async def __call__(self, scope, recieve , send):
        scope = dict(scope)
        query_string = scope["query_string"].decode()
        token = parse_qs(query_string).get("token")
        if token:
            scope["user"] = await self.get_user(token[0])
        else:
            scope["user"] = AnonymousUser()
        return await self.app(scope , recieve , send)
    @database_sync_to_async
    def get_user(self , raw_token):
        try:
            jwt_auth = JWTAuthentication()
            validated_token = jwt_auth.get_validated_token( raw_token )
            return jwt_auth.get_user(validated_token)
        except(InvalidToken , TokenError):
            return AnonymousUser()