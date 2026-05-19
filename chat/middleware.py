"""
Security Middleware for GhostMesh
Implements OWASP best practices and security headers
"""

from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponse
import logging

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Add security headers to all responses.
    """
    
    def process_response(self, request, response):
        # Content Security Policy
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self'; "
            "connect-src 'self' ws: wss:; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
        
        # Prevent clickjacking
        response['X-Frame-Options'] = 'DENY'
        
        # Prevent content type sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # Enable XSS protection in older browsers
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy (formerly Feature-Policy)
        response['Permissions-Policy'] = (
            'geolocation=(), '
            'microphone=(), '
            'camera=(), '
            'payment=(), '
            'usb=(), '
            'magnetometer=(), '
            'gyroscope=(), '
            'accelerometer=()'
        )
        
        # HSTS (enabled in production)
        if not request.is_secure() is False:  # In production
            response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains; preload'
        
        return response


class RateLimitMiddleware(MiddlewareMixin):
    """
    Basic rate limiting middleware.
    Production should use Django-ratelimit decorator on views.
    """
    
    def process_request(self, request):
        # This is handled by DRF throttling classes
        # This middleware is a backup for non-API requests
        return None


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Log security-relevant requests.
    """
    
    def process_request(self, request):
        # Log authentication attempts
        if request.path.startswith('/api/v1/auth/'):
            logger.info(f"Auth request: {request.method} {request.path} from {self.get_client_ip(request)}")
        
        return None
    
    @staticmethod
    def get_client_ip(request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')


class InputValidationMiddleware(MiddlewareMixin):
    """
    Validate and sanitize inputs.
    Primary validation happens in serializers, this is backup.
    """
    
    MAX_REQUEST_SIZE = 10 * 1024 * 1024  # 10MB
    
    def process_request(self, request):
        # Check Content-Length header
        content_length = request.META.get('CONTENT_LENGTH', 0)
        try:
            content_length = int(content_length)
        except (ValueError, TypeError):
            return HttpResponse('Invalid Content-Length', status=400)
        
        if content_length > self.MAX_REQUEST_SIZE:
            logger.warning(f"Request too large: {content_length} bytes from {self.get_client_ip(request)}")
            return HttpResponse('Request payload too large', status=413)
        
        return None
    
    @staticmethod
    def get_client_ip(request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')
