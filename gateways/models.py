from django.db import models

class Gateway(models.Model):
    name = models.CharField(max_length=100)
    success_rate = models.FloatField()
    latency = models.IntegerField()
    cost = models.FloatField()

    health = models.CharField(
        max_length=20,
        choices=[
            ("Active", "Active"),
            ("Inactive", "Inactive")
        ]
    )

    priority = models.IntegerField(default=1)

    is_active = models.BooleanField(
        default=True
    )

    status = models.CharField(
        max_length=20,
        default="CLOSED"
    )
    
    failure_count = models.IntegerField(
        default=0
    )

    def __str__(self):
        return self.name
    
class CircuitBreaker(models.Model):

    gateway = models.OneToOneField(
        Gateway,
        on_delete=models.CASCADE
    )

    state = models.CharField(
        max_length=20,
        choices=[
            ("CLOSED", "CLOSED"),
            ("OPEN", "OPEN"),
            ("HALF_OPEN", "HALF_OPEN")
        ],
        default="CLOSED"
    )

    failure_count = models.IntegerField(
        default=0
    )

    last_failure = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.gateway.name} - {self.state}"
    
class RoutingRule(models.Model):

    name = models.CharField(
        max_length=100
    )

    gateway = models.ForeignKey(
        Gateway,
        on_delete=models.CASCADE
    )

    priority = models.IntegerField(
        default=1
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.name} - "
            f"{self.gateway.name}"
        )