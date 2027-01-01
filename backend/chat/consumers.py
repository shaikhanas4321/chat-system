from channels.generic.websocket import AsyncWebsocketConsumer
import json
from django.db import models
from channels.db import database_sync_to_async
from chat.models import Conversation
class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
         user = self.scope["user"]
         if not user.is_authenticated:
             await self.close(code=4001)
             return
         self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
         is_member = await self.is_conversation_member(
             user.pk,
             self.conversation_id
         )
         if not is_member:
             await self.close(code=4003)
             return
         
         self.room_group_name = f"chat_{self.conversation_id}"

         await self.channel_layer.group_add(
              self.room_group_name,
              self.channel_name
         )
         await self.accept()



          
    async def disconnect(self, code):
         await self.channel_layer.group_discard(
              self.room_group_name,
              self.channel_name
         )
    async def receive(self, text_data ):
      data  = json.loads(text_data)
      message = data["message"]

      await self.channel_layer.group_send (
              self.room_group_name,{
              "type":"chat.message",
              "message": message
              }
         )
    async def chat_message(self, event):

        message = event["message"]

        await self.send(text_data=json.dumps({
            "message": message
        }))
    @database_sync_to_async
    def is_conversation_member(self, user_id ,conversation_id):
        return Conversation.objects.filter(id = conversation_id).filter(
            models.Q(user1_id = user_id) | 
            models.Q(user2_id = user_id)
        ).exists()