from django.contrib import admin
from .models import Gateway, CircuitBreaker, RoutingRule

admin.site.register(Gateway)
admin.site.register(CircuitBreaker)
admin.site.register(RoutingRule)