from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.permissions import CursorIdentityAuthentication, IsCursorAuthenticated
from apps.notifications.models import Notification
from apps.notifications.serializers import NotificationSerializer
from apps.notifications.tasks import dispatch_notification


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    authentication_classes = [CursorIdentityAuthentication]
    permission_classes = [IsCursorAuthenticated]
    search_fields = ["recipient", "subject", "related_entity"]
    filterset_fields = ["status", "channel"]
    ordering_fields = ["created_at"]

    def perform_create(self, serializer):
        notification = serializer.save()
        dispatch_notification.delay(notification.id)

    @action(detail=True, methods=["post"])
    def resend(self, request, pk=None):
        notification = self.get_object()
        notification.status = Notification.Status.PENDING
        notification.sent_at = None
        notification.save(update_fields=["status", "sent_at"])
        dispatch_notification.delay(notification.id)
        return Response(NotificationSerializer(notification).data, status=status.HTTP_202_ACCEPTED)
