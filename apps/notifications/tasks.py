from celery import shared_task
from django.conf import settings
from django.utils import timezone


@shared_task(bind=True, max_retries=3, default_retry_delay=5)
def dispatch_notification(self, notification_id: int):
    from apps.notifications.models import Notification

    try:
        notification = Notification.objects.get(pk=notification_id)
    except Notification.DoesNotExist:
        return {"ok": False, "reason": "missing"}

    # Local / demo dispatch: mark sent. In staging/prod this would call SES/Twilio/FCM.
    notification.status = Notification.Status.SENT
    notification.sent_at = timezone.now()
    notification.metadata = {
        **(notification.metadata or {}),
        "dispatch": "celery",
        "provider": "demo-local",
    }
    notification.save(update_fields=["status", "sent_at", "metadata"])
    return {"ok": True, "id": notification_id}


def enqueue_notification(notification_id: int):
    """Run synchronously when eager mode is enabled, else enqueue on Celery."""
    if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", True):
        return dispatch_notification(notification_id)
    return dispatch_notification.delay(notification_id)
