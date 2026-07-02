from django.contrib import admin
from .models import WebhookEvent


@admin.register(WebhookEvent)
class WebhookAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "event_type",
        "event_id",
        "processed",
        "created_at",
    )

    search_fields = (
        "event_type",
        "event_id",
    )

    list_filter = (
        "processed",
    )