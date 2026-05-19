"""
GhostMesh WebSocket Consumers
Real-time encrypted messaging with Channels and Redis
"""

import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from asgiref.sync import sync_to_async
from django.utils import timezone
from django.utils.html import escape
import base64

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time encrypted messaging.
    Handles authentication, room subscriptions, and message routing.
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        self.user = None
        self.session = None
        self.room = None
        self.room_id = self.scope['url_route']['kwargs'].get('room_id')
        
        # Validate authentication from URL query params
        try:
            query_string = self.scope.get('query_string', b'').decode()
            params = dict(item.split('=') for item in query_string.split('&') if '=' in item)
            
            token = params.get('token')
            device_fingerprint = params.get('device_fingerprint')
            
            if not token or not device_fingerprint:
                await self.close(code=4001)
                return
            
            # Authenticate user
            auth_result = await self.authenticate_token(token, device_fingerprint)
            if not auth_result:
                await self.close(code=4001)
                return
            
            self.user, self.session = auth_result
            
            # Validate room access
            room = await self.get_room(self.room_id)
            if not room:
                await self.close(code=4004)
                return
            
            # Check membership
            is_member = await self.check_room_membership(self.user, room)
            if not is_member:
                await self.close(code=4403)
                return
            
            self.room = room
            
            # Join room group
            room_group_name = f'room_{self.room_id}'
            await self.channel_layer.group_add(room_group_name, self.channel_name)
            await self.accept()
            
            # Notify users of presence
            await self.notify_user_joined()
            
            # Send connection confirmation
            await self.send(text_data=json.dumps({
                'type': 'connection_established',
                'status': 'connected',
                'room_id': str(self.room_id),
                'user_codename': self.user.codename
            }))
            
            logger.info(f"User {self.user.codename} connected to room {self.room.name}")
            
        except Exception as e:
            logger.error(f"Connection error: {str(e)}")
            await self.close(code=4000)
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        if self.room and self.user:
            # Leave room group
            room_group_name = f'room_{self.room_id}'
            await self.channel_layer.group_discard(room_group_name, self.channel_name)
            
            # Notify users of presence change
            await self.notify_user_left()
            
            logger.info(f"User {self.user.codename} disconnected from room {self.room.name}")
    
    async def receive(self, text_data):
        """Handle incoming WebSocket message."""
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            # Rate limiting per message type
            if not await self.rate_limit_check(message_type):
                await self.send_error('Rate limit exceeded', code=4429)
                return
            
            if message_type == 'encrypted_message':
                await self.handle_encrypted_message(data)
            elif message_type == 'typing':
                await self.handle_typing_indicator(data)
            elif message_type == 'file_transfer':
                await self.handle_file_transfer(data)
            elif message_type == 'ping':
                await self.send(text_data=json.dumps({'type': 'pong'}))
            else:
                await self.send_error('Unknown message type')
        
        except json.JSONDecodeError:
            await self.send_error('Invalid JSON')
        except Exception as e:
            logger.error(f"Receive error: {str(e)}")
            await self.send_error('Processing error')
    
    async def handle_encrypted_message(self, data):
        """
        Handle encrypted message.
        Server stores ciphertext, nonce, and tag.
        Plaintext never reaches server.
        """
        try:
            ciphertext = data.get('ciphertext')
            nonce = data.get('nonce')
            tag = data.get('tag')
            
            if not all([ciphertext, nonce, tag]):
                await self.send_error('Missing encryption parameters')
                return
            
            # Validate encryption parameters
            try:
                base64.b64decode(ciphertext)
                base64.b64decode(nonce)
                base64.b64decode(tag)
            except Exception:
                await self.send_error('Invalid base64 encoding')
                return
            
            # Store message
            message = await self.create_message(
                ciphertext=ciphertext,
                nonce=nonce,
                tag=tag,
                message_type=data.get('message_type', 'text')
            )
            
            if not message:
                await self.send_error('Failed to store message')
                return
            
            # Relay to room
            room_group_name = f'room_{self.room_id}'
            await self.channel_layer.group_send(
                room_group_name,
                {
                    'type': 'room.message',
                    'message_id': str(message.id),
                    'ciphertext': ciphertext,
                    'nonce': nonce,
                    'tag': tag,
                    'sender_codename': self.user.codename,
                    'sender_fingerprint': self.user.public_key_fingerprint,
                    'timestamp': message.created_at.isoformat(),
                }
            )
        
        except Exception as e:
            logger.error(f"Message handling error: {str(e)}")
            await self.send_error('Message processing failed')
    
    async def handle_typing_indicator(self, data):
        """Handle typing indicator."""
        try:
            is_typing = data.get('is_typing', False)
            
            # Relay to room
            room_group_name = f'room_{self.room_id}'
            await self.channel_layer.group_send(
                room_group_name,
                {
                    'type': 'room.typing',
                    'user_codename': self.user.codename,
                    'is_typing': is_typing,
                }
            )
        except Exception as e:
            logger.error(f"Typing error: {str(e)}")
    
    async def handle_file_transfer(self, data):
        """
        Handle encrypted file transfer.
        Files are relayed in chunks through WebSocket.
        """
        try:
            action = data.get('action')  # 'start', 'chunk', 'finish'
            
            if action == 'start':
                # Validate file metadata
                filename = escape(data.get('filename', 'file'))
                mime_type = data.get('mime_type', 'application/octet-stream')
                file_size = data.get('file_size', 0)
                
                # Size limits
                if file_size > 100 * 1024 * 1024:  # 100MB max
                    await self.send_error('File too large')
                    return
                
                # Store file transfer context
                self.transfer_id = data.get('transfer_id')
                self.transfer_filename = filename
                self.transfer_size = file_size
                self.transfer_mime = mime_type
            
            elif action == 'chunk':
                # Relay chunk to recipients
                chunk_data = data.get('chunk_data')
                chunk_index = data.get('chunk_index')
                
                room_group_name = f'room_{self.room_id}'
                await self.channel_layer.group_send(
                    room_group_name,
                    {
                        'type': 'room.file_chunk',
                        'transfer_id': self.transfer_id,
                        'chunk_index': chunk_index,
                        'chunk_data': chunk_data,
                        'sender_codename': self.user.codename,
                    }
                )
            
            elif action == 'finish':
                # Notify transfer complete
                room_group_name = f'room_{self.room_id}'
                await self.channel_layer.group_send(
                    room_group_name,
                    {
                        'type': 'room.file_complete',
                        'transfer_id': self.transfer_id,
                        'filename': self.transfer_filename,
                        'sender_codename': self.user.codename,
                    }
                )
        
        except Exception as e:
            logger.error(f"File transfer error: {str(e)}")
            await self.send_error('File transfer failed')
    
    # Channel layer group send handlers
    
    async def room_message(self, event):
        """Handle message from room group."""
        await self.send(text_data=json.dumps({
            'type': 'encrypted_message',
            'message_id': event['message_id'],
            'ciphertext': event['ciphertext'],
            'nonce': event['nonce'],
            'tag': event['tag'],
            'sender_codename': event['sender_codename'],
            'sender_fingerprint': event['sender_fingerprint'],
            'timestamp': event['timestamp'],
        }))
    
    async def room_typing(self, event):
        """Handle typing indicator from room group."""
        await self.send(text_data=json.dumps({
            'type': 'typing_indicator',
            'user_codename': event['user_codename'],
            'is_typing': event['is_typing'],
        }))
    
    async def room_file_chunk(self, event):
        """Handle file chunk from room group."""
        await self.send(text_data=json.dumps({
            'type': 'file_chunk',
            'transfer_id': event['transfer_id'],
            'chunk_index': event['chunk_index'],
            'chunk_data': event['chunk_data'],
            'sender_codename': event['sender_codename'],
        }))
    
    async def room_file_complete(self, event):
        """Handle file transfer complete from room group."""
        await self.send(text_data=json.dumps({
            'type': 'file_complete',
            'transfer_id': event['transfer_id'],
            'filename': event['filename'],
            'sender_codename': event['sender_codename'],
        }))
    
    async def room_presence(self, event):
        """Handle presence update from room group."""
        await self.send(text_data=json.dumps({
            'type': 'presence_update',
            'user_codename': event['user_codename'],
            'is_online': event['is_online'],
        }))
    
    # Utilities
    
    async def send_error(self, message, code=None):
        """Send error message to client."""
        await self.send(text_data=json.dumps({
            'type': 'error',
            'message': message,
            'code': code
        }))
    
    async def notify_user_joined(self):
        """Notify room of user joining."""
        room_group_name = f'room_{self.room_id}'
        await self.channel_layer.group_send(
            room_group_name,
            {
                'type': 'room.presence',
                'user_codename': self.user.codename,
                'is_online': True,
            }
        )
    
    async def notify_user_left(self):
        """Notify room of user leaving."""
        room_group_name = f'room_{self.room_id}'
        await self.channel_layer.group_send(
            room_group_name,
            {
                'type': 'room.presence',
                'user_codename': self.user.codename,
                'is_online': False,
            }
        )
    
    @database_sync_to_async
    def authenticate_token(self, token, device_fingerprint):
        """Authenticate WebSocket connection using token."""
        from .models import DeviceSession
        
        try:
            session = DeviceSession.objects.select_related('identity').get(
                session_token=token,
                status='active'
            )
            
            if session.device_fingerprint != device_fingerprint:
                return None
            
            if session.expires_at < timezone.now():
                session.status = 'terminated'
                session.save(update_fields=['status'])
                return None
            
            return (session.identity, session)
        except DeviceSession.DoesNotExist:
            return None
    
    @database_sync_to_async
    def get_room(self, room_id):
        """Get room by ID."""
        from .models import ChatRoom
        try:
            return ChatRoom.objects.get(id=room_id, is_active=True)
        except ChatRoom.DoesNotExist:
            return None
    
    @database_sync_to_async
    def check_room_membership(self, user, room):
        """Check if user is member of room."""
        from .models import RoomMember
        
        # Public rooms allow all authenticated users
        if room.room_type == 'public':
            return True
        
        # Private rooms require membership
        return RoomMember.objects.filter(
            room=room,
            identity=user,
            is_active=True
        ).exists()
    
    @database_sync_to_async
    def create_message(self, ciphertext, nonce, tag, message_type='text'):
        """Create encrypted message in database."""
        from .models import EncryptedMessage
        
        try:
            message = EncryptedMessage.objects.create(
                room=self.room,
                sender=self.user,
                ciphertext=ciphertext,
                nonce=nonce,
                tag=tag,
                message_type=message_type,
                status='sent'
            )
            return message
        except Exception as e:
            logger.error(f"Failed to create message: {str(e)}")
            return None
    
    async def rate_limit_check(self, message_type):
        """Simple rate limiting per message type."""
        # In production, use Django-ratelimit or similar
        # This is a placeholder
        return True
