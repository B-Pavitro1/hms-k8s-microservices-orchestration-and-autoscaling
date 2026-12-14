from django.test import TestCase

from apps.notifications.models import Notification
from apps.notifications.tasks import dispatch_notification


class NotificationTests(TestCase):
    def test_dispatch_marks_sent(self):
        n = Notification.objects.create(
            recipient="ops@example.com",
            subject="Hello",
            body="Body",
        )
        dispatch_notification(n.id)
        n.refresh_from_db()
        self.assertEqual(n.status, Notification.Status.SENT)
