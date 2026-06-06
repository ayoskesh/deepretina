from django.shortcuts import render


def login_page(request):
    return render(request, 'login.html')

def upload_page(request):
    return render(request, 'upload.html')

def results_page(request, analysis_id):
    return render(request, 'results.html', {'analysis_id': analysis_id})

def history_page(request):
    return render(request, 'history.html')

def register_page(request):
    return render(request, 'register.html')