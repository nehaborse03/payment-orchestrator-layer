# Payment Orchestration Layer

## Overview

Payment Orchestration Layer is a Django-based backend system that intelligently routes payments through multiple payment gateways while ensuring reliability, scalability, and fault tolerance.

The project implements Smart Routing, Circuit Breaker, Idempotency, Webhooks, Settlement, Refund, Reconciliation, Audit Logging and Analytics Dashboard.

---

## Features

- Smart Gateway Routing
- Circuit Breaker Pattern
- Payment State Machine
- Idempotency Key Support
- Webhook Processing
- Audit Logging
- Settlement Module
- Refund Module
- Reconciliation Engine
- Analytics Dashboard
- Django Admin Panel

---

## Tech Stack

- Python 3.13
- Django 5
- SQLite
- Bootstrap 5
- HTML/CSS
- Git & GitHub

---

## Modules

### Payments
- Create Payment
- Route Selection
- Authorization
- Capture
- Failed Payments

### Gateways
- Razorpay
- Stripe
- PayU

### Settlement
- Pending Settlement
- Settled Payments
- Settlement Amount

### Refund
- Full Refund
- Refund Logs

### Reconciliation
- Matched
- Mismatch
- Pending Reconciliation

### Analytics
- Revenue
- Success Rate
- Gateway Usage
- Settlement Statistics

---

## Run Project

```bash
git clone <repository_url>

cd payment-orchestrator-layer

pip install -r requirements.txt

python manage.py migrate

python manage.py runserver
```

---

## Author

Neha Borse
