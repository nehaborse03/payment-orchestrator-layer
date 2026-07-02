from django.shortcuts import render,redirect
from django.db.models import Sum, Count
from gateways.models import Gateway,RoutingRule
from .models import Transaction, AuditLog,Settlement,Refund,Reconciliation
from webhooks.models import WebhookEvent
from django.utils import timezone
from datetime import timedelta
import random
import uuid


def home(request):

    if not request.session.session_key:
        request.session.create()

    selected_gateway = None
    message = None

    if request.method == "POST":

        amount = request.POST.get("amount")
        key = request.POST.get("idempotency_key")

        existing_transaction = (
            Transaction.objects.filter(
                idempotency_key=key
            ).first()
        )

        if existing_transaction:

            total_transactions = Transaction.objects.count()

            total_amount = (
                Transaction.objects.aggregate(
                    Sum("amount")
                )["amount__sum"] or 0
            )

            gateways = Gateway.objects.all()

            return render(
                request,
                "home.html",
                {
                    "gateway": existing_transaction.gateway,
                    "message": (
                        f"Duplicate Request. "
                        f"Transaction "
                        f"{existing_transaction.id} "
                        f"already exists."
                    ),
                    "total_transactions": total_transactions,
                    "total_amount": total_amount,
                    "gateways": gateways,
                }
        )

        selected_gateway = select_gateway()

        

        if not selected_gateway:
            message = "No gateway available."

        else:

            # Transaction Create
            transaction = Transaction.objects.create(
                amount=amount,
                gateway=selected_gateway,
                state="CREATED",
                idempotency_key=key
            )

            # Log 1
            AuditLog.objects.create(
                transaction=transaction,
                old_state="-",
                new_state="CREATED",
                gateway_name=selected_gateway.name,
                message="Transaction Created"
            )

            # Route Selected
            old_state = transaction.state
            transaction.state = "ROUTE_SELECTED"
            transaction.save()

            AuditLog.objects.create(
                transaction=transaction,
                old_state=old_state,
                new_state="ROUTE_SELECTED",
                gateway_name=selected_gateway.name,
                message=f"Gateway Selected : {selected_gateway.name}"
            )

            # Authentication Started
            old_state = transaction.state
            transaction.state = "AUTH_INITIATED"
            transaction.save()

            AuditLog.objects.create(
                transaction=transaction,
                old_state=old_state,
                new_state="AUTH_INITIATED",
                gateway_name=selected_gateway.name,
                message="Authentication Started"
            )

            # Testing
            payment_state = random.choice(
                ["CAPTURED", "FAILED"]
            )

            # Success flow
            if payment_state == "CAPTURED":

                old_state = transaction.state
                transaction.state = "AUTHORISED"
                transaction.save()

                AuditLog.objects.create(
                    transaction=transaction,
                    old_state=old_state,
                    new_state="AUTHORISED",
                    gateway_name=selected_gateway.name,
                    message="Payment Authorised"
                )

                old_state = transaction.state
                transaction.state = "CAPTURE_INITIATED"
                transaction.save()

                AuditLog.objects.create(
                    transaction=transaction,
                    old_state=old_state,
                    new_state="CAPTURE_INITIATED",
                    gateway_name=selected_gateway.name,
                    message="Capture Started"
                )

            # Final State
            old_state = transaction.state
            transaction.state = payment_state
            transaction.save()

            # Webhook
            webhook = WebhookEvent.objects.create(
                transaction=transaction,
                event_type=f"payment.{payment_state.lower()}",
                payload=f"""
                {{
                    "transaction_id": {transaction.id},
                    "gateway": "{transaction.gateway.name}",
                    "amount": "{transaction.amount}",
                    "state": "{transaction.state}"
                }}
                """
            )

            existing = WebhookEvent.objects.filter(
                event_id=webhook.event_id,
                processed=True
            ).exclude(id=webhook.id).first()


            if existing:
               message = "Duplicate webhook ignored."
            else:
                webhook.processed = True
                webhook.save()

            # Final Audit Log
            AuditLog.objects.create(
                transaction=transaction,
                old_state=old_state,
                new_state=payment_state,
                gateway_name=selected_gateway.name,
                message=f"Payment {payment_state}"
            )

            # SUCCESS
            if payment_state == "CAPTURED":

                selected_gateway.failure_count = 0
                selected_gateway.status = "CLOSED"
                selected_gateway.save()

                circuit = selected_gateway.circuitbreaker
                circuit.state = "CLOSED"
                circuit.failure_count = 0
                circuit.save()

                Settlement.objects.create(
                    transaction=transaction,
                    gateway=selected_gateway,
                    amount=transaction.amount,
                    status="SETTLED",
                    settled_at=timezone.now()
                )

                message = (
                    f"Payment completed via "
                    f"{selected_gateway.name}"
                )

            # FAILED
            else:

                selected_gateway.failure_count += 1

                if selected_gateway.failure_count >= 3:

                    selected_gateway.status = "OPEN"
                    selected_gateway.save()

                    circuit = selected_gateway.circuitbreaker
                    circuit.state = "OPEN"
                    circuit.failure_count = (
                        selected_gateway.failure_count
                    )
                    circuit.last_failure = timezone.now()
                    circuit.save()

                else:
                    selected_gateway.save()

                # Backup Gateway
                next_gateway = get_next_gateway(
                    selected_gateway
                )

                if next_gateway:

                    retry = Transaction.objects.create(
                        amount=amount,
                        gateway=next_gateway,
                        state="CAPTURED"
                    )

                    retry_webhook = WebhookEvent.objects.create(
                        transaction=retry,
                        event_type="payment.captured",
                        payload=f"""
                        {{
                            "transaction_id": {retry.id},
                            "gateway": "{retry.gateway.name}",
                            "amount": "{retry.amount}",
                            "state": "{retry.state}"
                        }}
                        """
                    )

                    retry_webhook.processed = True
                    retry_webhook.save()

                    AuditLog.objects.create(
                        transaction=retry,
                        old_state="-",
                        new_state="CAPTURED",
                        gateway_name=next_gateway.name,
                        message=f"Retried via {next_gateway.name}"
                    )

                    message = (
                        f"{selected_gateway.name} Failed. "
                        f"Payment completed via "
                        f"{next_gateway.name}"
                    )

                else:
                    message = (
                        f"{selected_gateway.name} Failed. "
                        f"No backup gateway available."
                    )

    total_transactions = Transaction.objects.count()

    total_amount = (
        Transaction.objects.aggregate(
            Sum("amount")
        )["amount__sum"] or 0
    )

    gateways = Gateway.objects.all()

    return render(
        request,
        "home.html",
        {
            "gateway": selected_gateway,
            "message": message,
            "total_transactions": total_transactions,
            "total_amount": total_amount,
            "gateways": gateways,
            "idempotency_key": uuid.uuid4(),
        }
    )


def transactions(request):
    data = Transaction.objects.all().order_by("-id")

    return render(
        request,
        "transactions.html",
        {"transactions": data}
    )


def audit_logs(request):
    logs = AuditLog.objects.all().order_by("-id")

    return render(
        request,
        "audit_logs.html",
        {"logs": logs}
    )


def analytics(request):

    total_transactions = Transaction.objects.count()

    success_count = Transaction.objects.filter(
        state="CAPTURED"
    ).count()

    failed_count = Transaction.objects.filter(
        state="FAILED"
    ).count()

    pending_count = Transaction.objects.filter(
        state__in=[
            "CREATED",
            "ROUTE_SELECTED"
        ]
    ).count()

    settled_count = Settlement.objects.filter(
        status="SETTLED"
    ).count()

    pending_settlement = Settlement.objects.filter(
        status="PENDING"
    ).count()

    settled_amount = (
        Settlement.objects.filter(
            status="SETTLED"
        ).aggregate(
            Sum("amount")
        )["amount__sum"] or 0
    )

    gateway_stats = (
        Transaction.objects
        .values("gateway__name")
        .annotate(total=Count("id"))
    )

    gateway_success = (
        Transaction.objects
        .filter(state="CAPTURED")
        .values("gateway__name")
        .annotate(total=Count("id"))
    )

    revenue = (
        Transaction.objects
        .filter(state="CAPTURED")
        .aggregate(
            Sum("amount")
        )["amount__sum"] or 0
    )

    matched_count = Reconciliation.objects.filter(
        status="MATCHED"
    ).count()

    mismatch_count = Reconciliation.objects.filter(
        status="MISMATCH"
    ).count()

    pending_recon = Reconciliation.objects.filter(
        status="PENDING"
    ).count()

    recon_data = Reconciliation.objects.select_related(
        "transaction",
        "settlement"
    )

    return render(
        request,
        "analytics.html",
        {
            "total_transactions": total_transactions,
            "success_count": success_count,
            "failed_count": failed_count,
            "pending_count": pending_count,
            "gateway_stats": gateway_stats,
            "gateway_success": gateway_success,
            "revenue": revenue,
            "settled_count": settled_count,
            "pending_settlement": pending_settlement,   
            "settled_amount": settled_amount,
            "matched_count": matched_count,
            "mismatch_count": mismatch_count,
            "pending_recon": pending_recon,
            "recon_data": recon_data,
        }
    )


def select_gateway():

    rules = (
        RoutingRule.objects
        .filter(is_active=True)
        .order_by("priority")
    )

    for rule in rules:

        gateway = rule.gateway
        circuit = gateway.circuitbreaker

        if gateway.health != "Active":
            continue

        if gateway.status == "CLOSED":
            return gateway

        elif gateway.status == "OPEN":

            if (
                circuit.last_failure and
                timezone.now()
                - circuit.last_failure
                > timedelta(seconds=30)
            ):

                gateway.status = (
                    "HALF_OPEN"
                )
                gateway.save()

                circuit.state = (
                    "HALF_OPEN"
                )
                circuit.save()

                return gateway

    return None


def get_next_gateway(current_gateway):

    return (
        Gateway.objects
        .filter(
            health="Active",
            status="CLOSED",
            priority__gt=current_gateway.priority
        )
        .order_by("priority")
        .first()
    )

def refund_payment(request, transaction_id):

    transaction = Transaction.objects.get(id=transaction_id)

    if transaction.state != "CAPTURED":
        return redirect("/transactions/")

    Refund.objects.create(
        transaction=transaction,
        gateway=transaction.gateway,
        amount=transaction.amount,
        status="SUCCESS"
    )

    transaction.state = "REFUNDED"
    transaction.save()

    AuditLog.objects.create(
        transaction=transaction,
        old_state="CAPTURED",
        new_state="REFUNDED",
        gateway_name=transaction.gateway.name,
        message="Payment Refunded"
    )

    return redirect("/transactions/")


def run_reconciliation(request):

    transactions = Transaction.objects.filter(state="CAPTURED")

    for transaction in transactions:

        settlement = Settlement.objects.filter(
            transaction=transaction
        ).first()

        if settlement:

            if settlement.amount == transaction.amount:

                status = "MATCHED"
                remarks = "Settlement amount matched."

            else:

                status = "MISMATCH"
                remarks = "Amount mismatch."

        else:

            status = "PENDING"
            remarks = "Settlement not found."

        Reconciliation.objects.update_or_create(

            transaction=transaction,

            defaults={

                "settlement": settlement,
                "status": status,
                "remarks": remarks,

            }

        )

    return redirect("/analytics/")