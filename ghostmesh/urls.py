"""
GhostMesh URL Configuration
"""

from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from chat.views import (
    UserIdentityViewSet,
    ChatRoomViewSet,
    EncryptedMessageViewSet,
    SecurityEventViewSet,
    AuthenticationView,
    GuestLoginView,
    LogoutView,
    RefreshSessionView,
    DeviceSessionViewSet,
)

router = DefaultRouter()
router.register(r'identities', UserIdentityViewSet, basename='identity')
router.register(r'rooms', ChatRoomViewSet, basename='room')
router.register(r'messages', EncryptedMessageViewSet, basename='message')
router.register(r'security-events', SecurityEventViewSet, basename='security-event')
router.register(r'device-sessions', DeviceSessionViewSet, basename='device-session')

urlpatterns = [
    path('api/v1/', include(router.urls)),
    path('api/v1/auth/login/', AuthenticationView.as_view(), name='login'),
    path('api/v1/auth/guest-login/', GuestLoginView.as_view(), name='guest-login'),
    path('api/v1/auth/logout/', LogoutView.as_view(), name='logout'),
    path('api/v1/auth/refresh/', RefreshSessionView.as_view(), name='refresh'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
