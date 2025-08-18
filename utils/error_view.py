from django.http import JsonResponse

def handler404(request, exception):
    message = 'Path not found'
    return JsonResponse({'error': message}, status=404)

def handler500(request):
    message = 'Internal Server Error'
    return JsonResponse({'error': message}, status=500)
