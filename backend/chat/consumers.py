from channels.generic.websocket import AsyncWebsocketConsumer
import json
from django.db import models , IntegrityError , transaction
from channels.db import database_sync_to_async
from uuid import UUID
from chat.models import Conversation , Message
class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope["user"]
        print("USER ID:", user.pk)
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
         if hasattr(self, "room_group_name"):
            await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
    async def receive(self, text_data ):
      try:
        data  = json.loads(text_data)
      except (json.JSONDecodeError , TypeError):
          await self.send(text_data=json.dumps({
              "error ":"invalid JSON"
          }))
          return
      content = data.get("message")
      client_message_id = data.get("client_message_id")
      if not isinstance(content , str) or not content.strip():
          await self.send(text_data=json.dumps({
              "error":"message cannot be empty ."
          }))
          return
      content = content.strip()
      if len(content) > 5000:
          await self.send(text_data=json.dumps({
              "error": "Message is too long."
          }))
          return
      try:
          client_message_id = UUID(str(client_message_id))
      except(ValueError , TypeError , AttributeError):
          await self.send(text_data=json.dumps({
              "error": "Invalid client_message_id."
          }))
          return
      saved_message = await self.save_message(content , client_message_id)
      print("MESSAGE RECEIVED:", saved_message["id"])
      print("SENDING TO GROUP:", self.room_group_name)
      await self.send(text_data=json.dumps({
       "type": "message.ack",
       "client_message_id": str(client_message_id),
        "message_id": saved_message["id"],
        "status": "sent"       
      }))
      await self.channel_layer.group_send(
          self.room_group_name,
          {
              "type":"chat.message",
              
              **saved_message
          }
      )
      print("group send complete")
      
    async def chat_message(self, event):
        print("BROADCAST RECEIVED:", event)
        await self.send(text_data=json.dumps({
           "id": event["id"],
           "message": event["message"],
           "sender_id": event["sender_id"],
           "created_at": event["created_at"],
           "client_message_id":event["client_message_id"],
           "duplicate":event["duplicate"]
        }))

    @database_sync_to_async
    def is_conversation_member(self, user_id ,conversation_id):
        return Conversation.objects.filter(id = conversation_id).filter(
            models.Q(user1_id = user_id) | 
            models.Q(user2_id = user_id)
        ).exists()
    @database_sync_to_async
    def save_message(self , content , client_message_id):
        with transaction.atomic():
            message , created = Message.objects.get_or_create(
                conversation_id = self.conversation_id,
                sender_id = self.scope["user"].pk,
                client_message_id = client_message_id,
                defaults={
                    "content":content
                }
            )
   
        return {
        "id": message.id,
        "message": message.content,
        "sender_id": message.sender_id,
        "created_at": message.created_at.isoformat(),
        "client_message_id": str(message.client_message_id),
        "type": "chat.message",
        "duplicate": not created
        }