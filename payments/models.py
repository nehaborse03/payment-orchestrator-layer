from django.db import models
from gateways.models import Gateway
import uuid


class Transaction(models.Model):

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    gateway = models.ForeignKey(
        Gateway,
        on_delete=models.SET_NULL,
        null=True
    )

    STATE_CHOICES = [
    ("CREATED", "CREATED"),
    ("ROUTE_SELECTED", "ROUTE_SELECTED"),

    ("AUTH_INITIATED", "AUTH_INITIATED"),
    ("AUTHORISED", "AUTHORISED"),
    ("AUTH_FAILED", "AUTH_FAILED"),

    ("CAPTURE_INITIATED", "CAPTURE_INITIATED"),
    ("CAPTURED", "CAPTURED"),
    ("PARTIALLY_CAPTURED", "PARTIALLY_CAPTURED"),
    ("CAPTURE_FAILED", "CAPTURE_FAILED"),

    ("REFUND_INITIATED", "REFUND_INITIATED"),
    ("REFUNDED", "REFUNDED"),

    ("FAILED", "FAILED"),
]
    
    state = models.CharField(
        max_length=50,
        choices=STATE_CHOICES,
        default="CREATED"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    idempotency_key = models.CharField(
    max_length=100,
    unique=True,
    null=True,
    blank=True
)

    def __str__(self):
        return f"Transaction {self.id}"

class AuditLog(models.Model):

    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.CASCADE
    )

    old_state = models.CharField(max_length=50)

    new_state = models.CharField(max_length=50)

    gateway_name = models.CharField(
        max_length=100,
        blank=True
    )

    message = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    message = models.TextField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.old_state} -> {self.new_state}"
    

class Settlement(models.Model):

    transaction = models.OneToOneField(
        Transaction,
        on_delete=models.CASCADE
    )

    gateway = models.ForeignKey(
        "gateways.Gateway",
        on_delete=models.CASCADE
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        default="PENDING"
    )

    settled_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Settlement {self.transaction.id}"
    
class Refund(models.Model):

    STATUS = (
        ("PENDING", "Pending"),
        ("SUCCESS", "Success"),
        ("FAILED", "Failed"),
    )

    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.CASCADE
    )

    gateway = models.ForeignKey(
        "gateways.Gateway",
        on_delete=models.CASCADE
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS,
        default="PENDING"
    )

    refund_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Refund {self.transaction.id}"
    
class Reconciliation(models.Model):

    transaction = models.OneToOneField(
        Transaction,
        on_delete=models.CASCADE
    )

    settlement = models.ForeignKey(
        Settlement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        default="PENDING"
    )

    remarks = models.CharField(
        max_length=200,
        blank=True
    )

    checked_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"Recon {self.transaction.id}"