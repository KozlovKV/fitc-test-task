from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import UserCreationForm
from django.urls import include, path, reverse_lazy
from django.views.generic import CreateView, RedirectView

from receipts.api import openapi, receipts_api

urlpatterns = [
    path('api/receipts/', receipts_api, name='receipts-api'),
    path('openapi.json', openapi, name='openapi'),
    path('', RedirectView.as_view(pattern_name='receipts:list'), name='home'),
    path('admin/', admin.site.urls),
    path('accounts/login/', auth_views.LoginView.as_view(), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path(
        'accounts/register/',
        CreateView.as_view(
            form_class=UserCreationForm,
            template_name='registration/register.html',
            success_url=reverse_lazy('login'),
        ),
        name='register',
    ),
    path('receipts/', include('receipts.urls')),
]
