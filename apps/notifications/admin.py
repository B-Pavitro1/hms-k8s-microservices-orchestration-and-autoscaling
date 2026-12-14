from django.contrib import admin

from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("subject", "recipient", "channel", "status", "created_at")
    search_fields = ("subject", "recipient", "related_entity")
    list_filter = ("channel", "status")
