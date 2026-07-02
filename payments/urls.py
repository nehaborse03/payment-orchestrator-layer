from django.urls import path
from . import views


urlpatterns = [
    path('', views.home, name='home'),
    path('transactions/', views.transactions, name='transactions'),
    path("refund/<int:transaction_id>/",views.refund_payment,name="refund_payment",),
    path("reconciliation/", views.run_reconciliation, name="reconciliation"),
]