from django.urls import path

from . import views

app_name = 'receipts'
urlpatterns = [
    path('', views.receipt_list, name='list'),
    path('new/', views.register_receipt, name='new'),
]
