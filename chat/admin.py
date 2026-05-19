"""
GhostMesh Django Admin Configuration
"""

from django.contrib import admin
from .models import (
    UserIdentity, DeviceSession, ChatRoom, RoomMember,
    EncryptedMessage, FileAttachment, SecurityEvent
)


@admin.register(UserIdentity)
class UserIdentityAdmin(admin.ModelAdmin):
    list_display = ['codename', 'public_key_fingerprint', 'is_online', 'status', 'created_at']
    list_filter = ['status', 'is_online', 'created_at']
    search_fields = ['codename', 'public_key_fingerprint']
    readonly_fields = ['id', 'public_key_fingerprint', 'created_at', 'updated_at']
    fieldsets = (
        ('Identity', {
            'fields': ('id', 'codename', 'public_key_x25519', 'public_key_fingerprint')
        }),
        ('Account', {
            'fields': ('username', 'password_hash')
        }),
        ('Display', {
            'fields': ('avatar_sigil', 'avatar_color')
        }),
        ('Status', {
            'fields': ('status', 'is_online', 'last_seen')
        }),
        ('Security', {
            'fields': ('suspicious_login_attempts', 'last_suspicious_activity')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(DeviceSession)
class DeviceSessionAdmin(admin.ModelAdmin):
    list_display = ['device_name', 'identity', 'device_type', 'status', 'last_activity']
    list_filter = ['status', 'device_type', 'last_activity']
    search_fields = ['identity__codename', 'device_name', 'device_fingerprint']
    readonly_fields = ['id', 'session_token', 'created_at']


@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'room_type', 'is_active', 'member_count', 'created_at']
    list_filter = ['room_type', 'is_active', 'created_at']
    search_fields = ['name', 'slug']
    readonly_fields = ['id', 'created_at', 'updated_at']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(RoomMember)
class RoomMemberAdmin(admin.ModelAdmin):
    list_display = ['identity', 'room', 'role', 'is_active', 'joined_at']
    list_filter = ['role', 'is_active', 'joined_at']
    search_fields = ['identity__codename', 'room__name']
    readonly_fields = ['id', 'joined_at']


@admin.register(EncryptedMessage)
class EncryptedMessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'sender', 'room', 'message_type', 'status', 'created_at']
    list_filter = ['message_type', 'status', 'created_at']
    search_fields = ['sender__codename', 'room__name']
    readonly_fields = ['id', 'created_at', 'updated_at', 'ciphertext', 'nonce', 'tag']
    fieldsets = (
        ('Message Info', {
            'fields': ('id', 'room', 'sender', 'message_type', 'status')
        }),
        ('Encryption', {
            'fields': ('ciphertext', 'nonce', 'tag', 'encryption_version')
        }),
        ('Metadata', {
            'fields': ('content_preview', 'expires_at', 'is_deleted')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(FileAttachment)
class FileAttachmentAdmin(admin.ModelAdmin):
    list_display = ['original_filename', 'mime_type', 'file_size', 'status', 'created_at']
    list_filter = ['status', 'mime_type', 'created_at']
    search_fields = ['original_filename']
    readonly_fields = ['id', 'created_at', 'expires_at']


@admin.register(SecurityEvent)
class SecurityEventAdmin(admin.ModelAdmin):
    list_display = ['event_type', 'identity', 'severity', 'is_resolved', 'created_at']
    list_filter = ['event_type', 'severity', 'is_resolved', 'created_at']
    search_fields = ['identity__codename', 'description']
    readonly_fields = ['id', 'created_at', 'resolved_at']
    fieldsets = (
        ('Event', {
            'fields': ('id', 'identity', 'event_type', 'severity')
        }),
        ('Description', {
            'fields': ('description',)
        }),
        ('Context', {
            'fields': ('ip_address', 'user_agent', 'device_fingerprint')
        }),
        ('Status', {
            'fields': ('is_resolved', 'created_at', 'resolved_at')
        }),
    )
