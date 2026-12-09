from django.urls import path

from . import views

app_name = 'receipts'
urlpatterns = [
    path('', views.ReceiptListView.as_view(), name='list'),
    path('new/', views.ReceiptCreateView.as_view(), name='new'),
]
