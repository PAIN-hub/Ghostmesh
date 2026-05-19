"""
GhostMesh REST API Views
Core endpoints for authentication, messaging, and room management
"""

from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db.models import Q
import hashlib
from datetime import timedelta

from .models import (
    UserIdentity, DeviceSession, ChatRoom, RoomMember,
    EncryptedMessage, FileAttachment, SecurityEvent
)
from .serializers import (
    UserIdentitySerializer, UserIdentityCreateSerializer,
    DeviceSessionSerializer, ChatRoomSerializer, RoomMemberSerializer,
    EncryptedMessageSerializer, EncryptedMessageCreateSerializer,
    FileAttachmentSerializer, SecurityEventSerializer,
    LoginSerializer, GuestLoginSerializer
)
from .authentication import (
    generate_session_token, hash_password, verify_password,
    generate_device_fingerprint
)


class AuthenticationView(APIView):
    """
    Login with existing identity (with password).
    Returns session token for authenticated requests.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        identity = serializer.validated_data['identity']
        device_fingerprint = serializer.validated_data['device_fingerprint']
        device_type = serializer.validated_data.get('device_type', 'browser')
        device_name = serializer.validated_data.get('device_name', '')
        
        # Create device session
        session_token = generate_session_token()
        expires_at = timezone.now() + timedelta(days=30)
        
        session = DeviceSession.objects.create(
            identity=identity,
            device_fingerprint=device_fingerprint,
            session_token=session_token,
            device_type=device_type,
            device_name=device_name,
            ip_address=self.get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            expires_at=expires_at
        )
        
        # Log login event
        SecurityEvent.objects.create(
            identity=identity,
            event_type='login',
            severity='low',
            description=f'Login from {device_name} ({device_type})',
            ip_address=self.get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
        )
        
        # Update identity status
        identity.is_online = True
        identity.save(update_fields=['is_online'])
        
        return Response({
            'session_token': session_token,
            'expires_at': expires_at.isoformat(),
            'identity': UserIdentitySerializer(identity).data
        }, status=status.HTTP_200_OK)
    
    @staticmethod
    def get_client_ip(request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')


class GuestLoginView(APIView):
    """
    Create ephemeral guest identity.
    No password, no persistence across logouts.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = GuestLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        codename = serializer.validated_data['codename']
        public_key_x25519 = serializer.validated_data['public_key_x25519']
        avatar_sigil = serializer.validated_data['avatar_sigil']
        avatar_color = serializer.validated_data.get('avatar_color', '#00ffff')
        device_fingerprint = serializer.validated_data['device_fingerprint']
        device_type = serializer.validated_data.get('device_type', 'browser')
        device_name = serializer.validated_data.get('device_name', 'Guest Device')
        
        # Calculate public key fingerprint
        import base64
        key_bytes = base64.b64decode(public_key_x25519)
        key_fingerprint = hashlib.sha256(key_bytes).hexdigest()
        
        # Create new identity (guest - no username/password)
        identity = UserIdentity.objects.create(
            codename=codename,
            public_key_x25519=public_key_x25519,
            public_key_fingerprint=key_fingerprint,
            avatar_sigil=avatar_sigil,
            avatar_color=avatar_color,
            is_online=True
        )
        
        # Create device session
        session_token = generate_session_token()
        expires_at = timezone.now() + timedelta(hours=24)  # Guest expires after 24h
        
        session = DeviceSession.objects.create(
            identity=identity,
            device_fingerprint=device_fingerprint,
            session_token=session_token,
            device_type=device_type,
            device_name=device_name,
            ip_address=self.get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            expires_at=expires_at
        )
        
        # Log login event
        SecurityEvent.objects.create(
            identity=identity,
            event_type='login',
            severity='low',
            description=f'Guest login from {device_name}',
            ip_address=self.get_client_ip(request),
        )
        
        return Response({
            'session_token': session_token,
            'expires_at': expires_at.isoformat(),
            'identity': UserIdentitySerializer(identity).data
        }, status=status.HTTP_201_CREATED)
    
    @staticmethod
    def get_client_ip(request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')


class LogoutView(APIView):
    """
    Logout current session.
    Invalidates session token.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        identity, session = request.auth
        
        # Terminate session
        session.status = 'terminated'
        session.save(update_fields=['status'])
        
        # Log logout event
        SecurityEvent.objects.create(
            identity=identity,
            event_type='logout',
            severity='low',
            description=f'Logout from {session.device_name}',
        )
        
        # If no active sessions, mark as offline
        if not DeviceSession.objects.filter(identity=identity, status='active').exists():
            identity.is_online = False
            identity.save(update_fields=['is_online'])
        
        return Response({'status': 'logged out'}, status=status.HTTP_200_OK)


class RefreshSessionView(APIView):
    """
    Refresh session expiration.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        identity, session = request.auth
        
        # Extend expiration
        session.expires_at = timezone.now() + timedelta(days=30)
        session.save(update_fields=['expires_at'])
        
        return Response({
            'expires_at': session.expires_at.isoformat()
        }, status=status.HTTP_200_OK)


class UserIdentityViewSet(viewsets.ReadOnlyModelViewSet):
    """
    View user identities (public information only).
    """
    queryset = UserIdentity.objects.all()
    serializer_class = UserIdentitySerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Get current user's identity."""
        identity, session = request.auth
        serializer = self.get_serializer(identity)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def online(self, request):
        """List all online users."""
        identities = UserIdentity.objects.filter(is_online=True)
        serializer = self.get_serializer(identities, many=True)
        return Response(serializer.data)


class DeviceSessionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Manage device sessions.
    """
    serializer_class = DeviceSessionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only return sessions for current user."""
        identity, session = self.request.auth
        return DeviceSession.objects.filter(identity=identity).order_by('-last_activity')
    
    @action(detail='pk', methods=['post'])
    def revoke(self, request, pk=None):
        """Revoke a device session."""
        identity, current_session = request.auth
        session = get_object_or_404(DeviceSession, id=pk, identity=identity)
        
        session.status = 'revoked'
        session.save(update_fields=['status'])
        
        return Response({'status': 'revoked'}, status=status.HTTP_200_OK)


class ChatRoomViewSet(viewsets.ModelViewSet):
    """
    Create, list, and manage chat rooms.
    """
    queryset = ChatRoom.objects.filter(is_active=True)
    serializer_class = ChatRoomSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only show rooms user is member of or public rooms."""
        identity, session = self.request.auth
        return ChatRoom.objects.filter(
            Q(room_type='public', is_active=True) |
            Q(members__identity=identity, is_active=True)
        ).distinct()
    
    def perform_create(self, serializer):
        """Create room with current user as creator."""
        identity, session = self.request.auth
        room = serializer.save(creator=identity)
        
        # Add creator as owner
        RoomMember.objects.create(
            room=room,
            identity=identity,
            role='owner'
        )
    
    @action(detail='pk', methods=['post'])
    def join(self, request, pk=None):
        """Join a room."""
        identity, session = request.auth
        room = get_object_or_404(ChatRoom, id=pk, is_active=True)
        
        # Check if already member
        member, created = RoomMember.objects.get_or_create(
            room=room,
            identity=identity
        )
        
        if not created:
            member.is_active = True
            member.joined_at = timezone.now()
            member.save(update_fields=['is_active', 'joined_at'])
        
        # Update member count
        room.member_count = room.members.filter(is_active=True).count()
        room.save(update_fields=['member_count'])
        
        return Response(RoomMemberSerializer(member).data, status=status.HTTP_200_OK)
    
    @action(detail='pk', methods=['post'])
    def leave(self, request, pk=None):
        """Leave a room."""
        identity, session = request.auth
        room = get_object_or_404(ChatRoom, id=pk)
        
        member = get_object_or_404(RoomMember, room=room, identity=identity)
        member.is_active = False
        member.left_at = timezone.now()
        member.save(update_fields=['is_active', 'left_at'])
        
        # Update member count
        room.member_count = room.members.filter(is_active=True).count()
        room.save(update_fields=['member_count'])
        
        return Response({'status': 'left'}, status=status.HTTP_200_OK)


class EncryptedMessageViewSet(viewsets.ReadOnlyModelViewSet):
    """
    View encrypted messages in rooms.
    Messages are created via WebSocket for real-time delivery.
    """
    serializer_class = EncryptedMessageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only show messages from rooms user is member of."""
        identity, session = self.request.auth
        return EncryptedMessage.objects.filter(
            room__members__identity=identity,
            room__members__is_active=True,
            is_deleted=False
        ).select_related('sender', 'room').order_by('created_at')
    
    @action(detail='pk', methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark message as read."""
        message = get_object_or_404(EncryptedMessage, id=pk)
        message.status = 'read'
        message.save(update_fields=['status'])
        return Response(self.get_serializer(message).data)


class SecurityEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    View security events for current user.
    """
    serializer_class = SecurityEventSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only return events for current user."""
        identity, session = self.request.auth
        return SecurityEvent.objects.filter(identity=identity).order_by('-created_at')
