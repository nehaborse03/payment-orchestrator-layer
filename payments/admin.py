from django.contrib import admin
from .models import Refund, Settlement, Transaction, AuditLog, Reconciliation

admin.site.register(Transaction)
admin.site.register(AuditLog)
admin.site.register(Settlement)
admin.site.register(Refund)
admin.site.register(Reconciliation)