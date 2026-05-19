"""
GhostMesh Database Models
Core data structures for encrypted messaging, user identities, and session management
"""

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.utils import timezone
import uuid
import hashlib


class UserIdentity(models.Model):
    """
    Anonymous user identity with optional persistence.
    Users can login to recover their identity or use guest mode.
    """
    IDENTITY_STATUS = [
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('deleted', 'Deleted'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    codename = models.CharField(max_length=50, unique=True, db_index=True)
    
    # User account (optional for persistence)
    username = models.CharField(max_length=100, unique=True, null=True, blank=True)
    password_hash = models.CharField(max_length=255, null=True, blank=True)
    
    # Cryptographic identity
    public_key_x25519 = models.TextField(help_text="X25519 public key (base64)")
    public_key_fingerprint = models.CharField(
        max_length=64, 
        unique=True, 
        db_index=True,
        help_text="SHA256 fingerprint of public key"
    )
    
    # Avatar and display
    avatar_sigil = models.CharField(max_length=256, help_text="SVG sigil representation")
    avatar_color = models.CharField(max_length=7, default='#00ffff')
    
    # Status tracking
    status = models.CharField(
        max_length=20, 
        choices=IDENTITY_STATUS, 
        default='active',
        db_index=True
    )
    
    # Presence
    is_online = models.BooleanField(default=False, db_index=True)
    last_seen = models.DateTimeField(auto_now=True, db_index=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Security
    suspicious_login_attempts = models.IntegerField(default=0)
    last_suspicious_activity = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-last_seen']
        indexes = [
            models.Index(fields=['status', 'is_online']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.codename} ({self.id})"


class DeviceSession(models.Model):
    """
    Device fingerprint and session tracking for multi-device support.
    Survives logout and reconnection.
    """
    SESSION_STATUS = [
        ('active', 'Active'),
        ('terminated', 'Terminated'),
        ('revoked', 'Revoked'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    identity = models.ForeignKey(UserIdentity, on_delete=models.CASCADE, related_name='device_sessions')
    
    # Device identification
    device_fingerprint = models.CharField(
        max_length=255, 
        db_index=True,
        help_text="SHA256 hash of device characteristics"
    )
    device_name = models.CharField(max_length=255, blank=True)
    device_type = models.CharField(max_length=50, default='browser')  # browser, mobile, desktop
    
    # Session management
    session_token = models.CharField(max_length=255, unique=True, db_index=True)
    status = models.CharField(
        max_length=20, 
        choices=SESSION_STATUS, 
        default='active',
        db_index=True
    )
    
    # Activity tracking
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    last_activity = models.DateTimeField(auto_now=True, db_index=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(db_index=True)
    
    class Meta:
        ordering = ['-last_activity']
        indexes = [
            models.Index(fields=['identity', 'status']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"Session {self.device_name} ({self.device_type})"


class ChatRoom(models.Model):
    """
    Chat rooms with public/private/temporary modes.
    Messages are end-to-end encrypted before reaching server.
    """
    ROOM_TYPE = [
        ('public', 'Public'),
        ('private', 'Private'),
        ('blackout', 'Blackout (Temporary)'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    
    description = models.TextField(blank=True)
    
    # Room configuration
    room_type = models.CharField(
        max_length=20, 
        choices=ROOM_TYPE, 
        default='public',
        db_index=True
    )
    is_ephemeral = models.BooleanField(default=False, help_text="Auto-delete after timeout")
    max_members = models.IntegerField(default=1000)
    
    # Creator (optional, for private rooms)
    creator = models.ForeignKey(
        UserIdentity, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='created_rooms'
    )
    
    # Status
    is_active = models.BooleanField(default=True, db_index=True)
    
    # Room encryption metadata (NOT the keys - keys exchange happens client-side)
    room_key_id = models.CharField(
        max_length=64, 
        blank=True,
        help_text="Public identifier for room encryption context"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    
    member_count = models.IntegerField(default=0, db_index=True)
    
    class Meta:
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['room_type', 'is_active']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return self.name


class RoomMember(models.Model):
    """
    Room membership tracking with join/leave events.
    """
    ROLE = [
        ('member', 'Member'),
        ('moderator', 'Moderator'),
        ('owner', 'Owner'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='members')
    identity = models.ForeignKey(UserIdentity, on_delete=models.CASCADE, related_name='room_memberships')
    
    role = models.CharField(max_length=20, choices=ROLE, default='member')
    
    # Membership status
    is_active = models.BooleanField(default=True)
    is_muted = models.BooleanField(default=False)
    
    # Per-user room encryption context (if needed)
    user_room_key_id = models.CharField(max_length=64, blank=True)
    
    # Timestamps
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ('room', 'identity')
        indexes = [
            models.Index(fields=['room', 'is_active']),
            models.Index(fields=['identity']),
        ]
    
    def __str__(self):
        return f"{self.identity.codename} in {self.room.name}"


class EncryptedMessage(models.Model):
    """
    Encrypted messages - server stores ciphertext only.
    Plaintext NEVER reaches the server.
    """
    MESSAGE_STATUS = [
        ('sent', 'Sent'),
        ('delivered', 'Delivered'),
        ('read', 'Read'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(UserIdentity, on_delete=models.CASCADE, related_name='sent_messages')
    
    # Encrypted content - Base64 encoded
    ciphertext = models.TextField(help_text="AES-GCM encrypted message (base64)")
    
    # Encryption metadata
    nonce = models.CharField(max_length=32, help_text="IV/Nonce for GCM (base64)")
    tag = models.CharField(max_length=32, help_text="GCM authentication tag (base64)")
    
    # Optional encryption headers
    encryption_version = models.CharField(max_length=10, default='1.0')
    
    # Message metadata (encrypted on client, decrypted on client)
    content_preview = models.CharField(
        max_length=100, 
        blank=True,
        help_text="First 100 chars for search (encrypted/hashed)"
    )
    
    # Message properties
    message_type = models.CharField(
        max_length=20,
        default='text',
        choices=[('text', 'Text'), ('file', 'File'), ('system', 'System')]
    )
    
    status = models.CharField(max_length=20, choices=MESSAGE_STATUS, default='sent')
    
    # Time-based deletion
    expires_at = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['room', 'created_at']),
            models.Index(fields=['sender']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Message by {self.sender.codename} in {self.room.name}"


class FileAttachment(models.Model):
    """
    Encrypted file transfers - P2P relay through server.
    Files NOT permanently stored - relayed in real-time.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    message = models.ForeignKey(
        EncryptedMessage, 
        on_delete=models.CASCADE, 
        related_name='attachments',
        null=True,
        blank=True
    )
    
    # File metadata
    filename = models.CharField(max_length=255)
    original_filename = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=100)
    file_size = models.BigIntegerField()
    
    # Encryption metadata
    encrypted_blob = models.BinaryField(help_text="Encrypted file data (temporary)")
    
    # Transfer status
    STATUS_CHOICES = [
        ('uploading', 'Uploading'),
        ('ready', 'Ready'),
        ('downloaded', 'Downloaded'),
        ('expired', 'Expired'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='uploading')
    
    # Download tracking
    downloaded_count = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(help_text="Auto-delete file after this time")
    
    class Meta:
        indexes = [
            models.Index(fields=['status', 'expires_at']),
        ]
    
    def __str__(self):
        return self.original_filename


class SecurityEvent(models.Model):
    """
    Security event logging for suspicious activities and auditing.
    """
    EVENT_TYPE = [
        ('login', 'Login'),
        ('logout', 'Logout'),
        ('failed_login', 'Failed Login'),
        ('key_regeneration', 'Key Regeneration'),
        ('suspicious_activity', 'Suspicious Activity'),
        ('file_upload', 'File Upload'),
        ('device_revoked', 'Device Revoked'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    identity = models.ForeignKey(
        UserIdentity, 
        on_delete=models.CASCADE, 
        related_name='security_events'
    )
    
    event_type = models.CharField(
        max_length=50, 
        choices=EVENT_TYPE,
        db_index=True
    )
    
    description = models.TextField()
    severity = models.CharField(
        max_length=20,
        choices=[('low', 'Low'), ('medium', 'Medium'), ('high', 'High'), ('critical', 'Critical')],
        default='low'
    )
    
    # Context
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    device_fingerprint = models.CharField(max_length=255, blank=True)
    
    # Status
    is_resolved = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['identity', 'created_at']),
            models.Index(fields=['severity']),
        ]
    
    def __str__(self):
        return f"{self.event_type} - {self.identity.codename}"
