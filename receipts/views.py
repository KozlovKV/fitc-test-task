from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def receipt_list(request):
    return render(request, 'receipts/list.html')


@login_required
def register_receipt(request):
    return render(request, 'receipts/new.html')
