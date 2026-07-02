from django.http import JsonResponse

def webhook_test(request):
    return JsonResponse({
        "status": "success",
        "message": "Webhook received"
    })

def payment_webhook(request):

    return JsonResponse({
        "status": "success",
        "message": "Webhook Received"
    })