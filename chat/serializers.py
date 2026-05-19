"""
GhostMesh Serializers
Data validation and transformation for API endpoints
"""

from rest_framework import serializers
from django.utils import timezone
import base64
import re
from .models import (
    UserIdentity, DeviceSession, ChatRoom, RoomMember,
    EncryptedMessage, FileAttachment, SecurityEvent
)


class UserIdentitySerializer(serializers.ModelSerializer):
    """Serialize user identity information."""
    
    class Meta:
        model = UserIdentity
        fields = [
            'id', 'codename', 'public_key_fingerprint', 'avatar_sigil',
            'avatar_color', 'is_online', 'last_seen', 'created_at', 'status'
        ]
        read_only_fields = ['id', 'public_key_fingerprint', 'last_seen', 'created_at', 'status']


class UserIdentityCreateSerializer(serializers.Serializer):
    """
    Create new user identity with X25519 public key.
    """
    codename = serializers.CharField(max_length=50, required=True)
    public_key_x25519 = serializers.CharField(required=True, help_text="Base64 encoded X25519 public key")
    avatar_sigil = serializers.CharField(required=True, help_text="SVG sigil representation")
    avatar_color = serializers.CharField(default='#00ffff', required=False)
    
    def validate_codename(self, value):
        """Validate codename format and uniqueness."""
        # Only alphanumeric and underscores, 3-50 chars
        if not re.match(r'^[a-zA-Z0-9_]{3,50}$', value):
            raise serializers.ValidationError(
                "Codename must be 3-50 characters, alphanumeric and underscores only."
            )
        
        if UserIdentity.objects.filter(codename=value).exists():
            raise serializers.ValidationError("This codename is already taken.")
        
        return value
    
    def validate_public_key_x25519(self, value):
        """Validate X25519 public key format."""
        try:
            decoded = base64.b64decode(value)
            if len(decoded) != 32:  # X25519 public key is 32 bytes
                raise ValueError("Invalid key length")
        except Exception:
            raise serializers.ValidationError("Invalid base64 encoded X25519 public key.")
        return value
    
    def validate_avatar_sigil(self, value):
        """Basic SVG validation."""
        if not value.startswith('<svg'):
            raise serializers.ValidationError("Avatar sigil must be valid SVG.")
        if len(value) > 5000:
            raise serializers.ValidationError("Avatar sigil is too large.")
        return value


class DeviceSessionSerializer(serializers.ModelSerializer):
    """Serialize device session information."""
    
    class Meta:
        model = DeviceSession
        fields = [
            'id', 'device_name', 'device_type', 'status',
            'ip_address', 'last_activity', 'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'ip_address', 'last_activity', 'created_at', 'expires_at']


class ChatRoomSerializer(serializers.ModelSerializer):
    """Serialize chat room information."""
    creator_codename = serializers.CharField(source='creator.codename', read_only=True)
    
    class Meta:
        model = ChatRoom
        fields = [
            'id', 'name', 'slug', 'description', 'room_type',
            'is_active', 'created_at', 'updated_at', 'member_count',
            'creator_codename', 'is_ephemeral', 'expires_at'
        ]
        read_only_fields = [
            'id', 'slug', 'created_at', 'updated_at', 'member_count', 'creator_codename'
        ]


class RoomMemberSerializer(serializers.ModelSerializer):
    """Serialize room membership information."""
    identity_codename = serializers.CharField(source='identity.codename', read_only=True)
    
    class Meta:
        model = RoomMember
        fields = [
            'id', 'identity_codename', 'role', 'is_active',
            'is_muted', 'joined_at'
        ]
        read_only_fields = ['id', 'identity_codename', 'joined_at']


class EncryptedMessageSerializer(serializers.ModelSerializer):
    """
    Serialize encrypted messages.
    Server stores only ciphertext, nonce, and tag.
    """
    sender_codename = serializers.CharField(source='sender.codename', read_only=True)
    
    class Meta:
        model = EncryptedMessage
        fields = [
            'id', 'ciphertext', 'nonce', 'tag',
            'encryption_version', 'sender_codename', 'created_at',
            'message_type', 'status', 'expires_at'
        ]
        read_only_fields = [
            'id', 'sender_codename', 'created_at', 'status'
        ]


class EncryptedMessageCreateSerializer(serializers.Serializer):
    """
    Create encrypted message.
    Client sends pre-encrypted ciphertext, nonce, and tag.
    """
    ciphertext = serializers.CharField(
        required=True,
        help_text="Base64 encoded AES-GCM ciphertext"
    )
    nonce = serializers.CharField(
        required=True,
        help_text="Base64 encoded IV/Nonce (12 bytes for GCM)"
    )
    tag = serializers.CharField(
        required=True,
        help_text="Base64 encoded GCM authentication tag (16 bytes)"
    )
    message_type = serializers.ChoiceField(
        choices=['text', 'file'],
        default='text'
    )
    expires_in_minutes = serializers.IntegerField(
        required=False,
        help_text="Minutes until message auto-deletes (0 = never)"
    )
    
    def validate_ciphertext(self, value):
        """Validate ciphertext is valid base64 and reasonable size."""
        try:
            decoded = base64.b64decode(value)
            if len(decoded) > 65536:  # 64KB max
                raise ValueError("Ciphertext too large")
        except Exception:
            raise serializers.ValidationError("Invalid base64 ciphertext.")
        return value
    
    def validate_nonce(self, value):
        """Validate nonce is base64 encoded 12 bytes."""
        try:
            decoded = base64.b64decode(value)
            if len(decoded) != 12:
                raise ValueError("Nonce must be 12 bytes")
        except Exception:
            raise serializers.ValidationError("Invalid nonce. Must be base64 encoded 12-byte value.")
        return value
    
    def validate_tag(self, value):
        """Validate tag is base64 encoded 16 bytes."""
        try:
            decoded = base64.b64decode(value)
            if len(decoded) != 16:
                raise ValueError("Tag must be 16 bytes")
        except Exception:
            raise serializers.ValidationError("Invalid tag. Must be base64 encoded 16-byte value.")
        return value


class FileAttachmentSerializer(serializers.ModelSerializer):
    """Serialize file attachment metadata."""
    
    class Meta:
        model = FileAttachment
        fields = [
            'id', 'original_filename', 'mime_type', 'file_size',
            'status', 'created_at', 'expires_at'
        ]
        read_only_fields = ['id', 'created_at', 'expires_at']


class SecurityEventSerializer(serializers.ModelSerializer):
    """Serialize security event information."""
    
    class Meta:
        model = SecurityEvent
        fields = [
            'id', 'event_type', 'severity', 'description',
            'created_at', 'is_resolved'
        ]
        read_only_fields = ['id', 'created_at']


class LoginSerializer(serializers.Serializer):
    """
    User login with optional password recovery.
    """
    codename = serializers.CharField(required=True)
    password = serializers.CharField(
        required=False,
        write_only=True,
        help_text="Password for persistent identity (optional for guest)"
    )
    device_name = serializers.CharField(max_length=255, required=False)
    device_type = serializers.ChoiceField(
        choices=['browser', 'mobile', 'desktop'],
        default='browser'
    )
    device_fingerprint = serializers.CharField(
        required=True,
        help_text="SHA256 hash of device characteristics"
    )
    
    def validate(self, attrs):
        """Validate login credentials."""
        codename = attrs.get('codename')
        password = attrs.get('password')
        
        try:
            identity = UserIdentity.objects.get(codename=codename)
        except UserIdentity.DoesNotExist:
            raise serializers.ValidationError("Codename not found.")
        
        # If password provided, validate it
        if password:
            from .authentication import verify_password
            if not identity.password_hash or not verify_password(password, identity.password_hash):
                # Log failed login attempt
                SecurityEvent.objects.create(
                    identity=identity,
                    event_type='failed_login',
                    severity='medium',
                    description='Failed login attempt with wrong password'
                )
                raise serializers.ValidationError("Invalid password.")
        else:
            # Guest login - identity must be marked for guest access
            if identity.username:  # If has username, requires password
                raise serializers.ValidationError("This identity requires password login.")
        
        attrs['identity'] = identity
        return attrs


class GuestLoginSerializer(serializers.Serializer):
    """
    Create new ephemeral guest identity.
    """
    codename = serializers.CharField(max_length=50, required=True)
    public_key_x25519 = serializers.CharField(required=True)
    avatar_sigil = serializers.CharField(required=True)
    avatar_color = serializers.CharField(default='#00ffff', required=False)
    device_name = serializers.CharField(max_length=255, required=False)
    device_type = serializers.ChoiceField(
        choices=['browser', 'mobile', 'desktop'],
        default='browser'
    )
    device_fingerprint = serializers.CharField(required=True)
    
    def validate_codename(self, value):
        """Validate codename is unique."""
        if UserIdentity.objects.filter(codename=value).exists():
            raise serializers.ValidationError("This codename is already taken.")
        return value
