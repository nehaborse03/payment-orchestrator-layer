from django.urls import path
from .views import payment_webhook, webhook_test

urlpatterns = [
    path('', webhook_test),
    path('', payment_webhook,name='payment_webhook'),
]