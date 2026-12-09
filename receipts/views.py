from django.contrib.auth.decorators import login_required
from django.shortcuts import render


@login_required
def receipt_list(request):
    rows = [
        {'status': 'pending', 'status_label': 'На проверке', 'amount': 1200},
        {'status': 'won', 'status_label': 'Вы выиграли', 'amount': 1600},
    ]
    page = {'count': 2, 'results': rows, 'number': 1, 'pages': 1}
    return render(request, 'receipts/list.html', {'page': page})


@login_required
def register_receipt(request):
    return render(
        request, 'receipts/new.html', {'zones': ['Europe/Moscow', 'Asia/Novosibirsk']}
    )
