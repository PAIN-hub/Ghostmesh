"""
GhostMesh Authentication System
Token-based authentication with device fingerprint validation
"""

import hashlib
import hmac
from rest_framework.authentication import TokenAuthentication as DRFTokenAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.utils.encoding import smart_bytes
from .models import UserIdentity, DeviceSession
from django.utils import timezone


class TokenAuthentication(DRFTokenAuthentication):
    """
    Extended token authentication with device fingerprint validation.
    Every request must include device fingerprint in headers.
    """
    
    keyword = 'Bearer'
    
    def authenticate(self, request):
        """
        Authenticate using session token + device fingerprint.
        """
        # Get Authorization header
        auth = self.get_authorization_header(request).split()
        
        if not auth or auth[0].lower() != self.keyword.lower().encode():
            return None
        
        if len(auth) == 1:
            raise AuthenticationFailed('Invalid token header. No credentials provided.')
        elif len(auth) > 2:
            raise AuthenticationFailed('Invalid token header. Token string should not contain spaces.')
        
        try:
            token = auth[1].decode()
        except UnicodeError:
            raise AuthenticationFailed('Invalid token header. Token string should not contain invalid characters.')
        
        # Get device fingerprint from headers
        device_fingerprint = request.META.get('HTTP_X_DEVICE_FINGERPRINT')
        if not device_fingerprint:
            raise AuthenticationFailed('Missing device fingerprint. Please include X-Device-Fingerprint header.')
        
        # Lookup session
        try:
            session = DeviceSession.objects.select_related('identity').get(
                session_token=token,
                status='active'
            )
        except DeviceSession.DoesNotExist:
            raise AuthenticationFailed('Invalid token or session terminated.')
        
        # Validate device fingerprint
        if session.device_fingerprint != device_fingerprint:
            # Log suspicious activity
            from .models import SecurityEvent
            SecurityEvent.objects.create(
                identity=session.identity,
                event_type='suspicious_activity',
                severity='high',
                description='Device fingerprint mismatch - possible session hijack attempt',
                ip_address=self.get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
            )
            raise AuthenticationFailed('Device fingerprint mismatch. Session may have been compromised.')
        
        # Validate expiration
        if session.expires_at < timezone.now():
            session.status = 'terminated'
            session.save(update_fields=['status'])
            raise AuthenticationFailed('Session expired.')
        
        # Update last activity
        session.last_activity = timezone.now()
        session.ip_address = self.get_client_ip(request)
        session.save(update_fields=['last_activity', 'ip_address'])
        
        # Update identity online status
        identity = session.identity
        identity.is_online = True
        identity.save(update_fields=['is_online'])
        
        return (identity, session)
    
    @staticmethod
    def get_client_ip(request):
        """Extract client IP from request, accounting for proxies."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', '')
        return ip


def generate_session_token():
    """Generate a cryptographically secure session token."""
    import secrets
    token = secrets.token_urlsafe(64)
    return token


def verify_password(password, password_hash):
    """
    Verify password using PBKDF2-based hashing.
    Uses Django's built-in password verification.
    """
    from django.contrib.auth.hashers import check_password
    return check_password(password, password_hash)


def hash_password(password):
    """Hash password using Django's PBKDF2 hasher."""
    from django.contrib.auth.hashers import make_password
    return make_password(password)


def generate_device_fingerprint(user_agent, accept_language, timezone_offset):
    """
    Generate device fingerprint from browser characteristics.
    This is a server-side verification - client sends the same data.
    """
    fingerprint_data = f"{user_agent}:{accept_language}:{timezone_offset}"
    fingerprint = hashlib.sha256(fingerprint_data.encode()).hexdigest()
    return fingerprint


class WebSocketTokenAuthentication:
    """
    WebSocket authentication using query parameter tokens.
    """
    
    @staticmethod
    def get_user_from_token(token, device_fingerprint):
        """
        Validate WebSocket token and return user/session.
        Returns tuple (identity, session) or raises exception.
        """
        try:
            session = DeviceSession.objects.select_related('identity').get(
                session_token=token,
                status='active'
            )
        except DeviceSession.DoesNotExist:
            return None
        
        # Validate device fingerprint
        if session.device_fingerprint != device_fingerprint:
            return None
        
        # Validate expiration
        if session.expires_at < timezone.now():
            session.status = 'terminated'
            session.save(update_fields=['status'])
            return None
        
        return (session.identity, session)
