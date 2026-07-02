from django.db import models
from payments.models import Transaction
import uuid


class WebhookEvent(models.Model):

    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.CASCADE
    )

    event_type = models.CharField(
        max_length=100
    )

    payload = models.TextField()

    event_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    processed = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.event_type}"