from django import forms
from django.contrib import admin

from .models import Receipt, ReceiptStatus


class ModerationForm(forms.ModelForm):
    class Meta:
        model = Receipt
        fields = ('status', 'rejection_reason')

    def clean(self):
        data = super().clean()
        if data.get('status') == ReceiptStatus.REJECTED:
            if not data.get('rejection_reason'):
                self.add_error('rejection_reason', 'Укажите причину отказа.')
        else:
            data['rejection_reason'] = ''
        return data


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    form = ModerationForm
    list_display = ('fn', 'fd', 'fp', 'owner', 'amount', 'status', 'registered_at')
    list_filter = ('status',)
    readonly_fields = (
        'owner',
        'fn',
        'fd',
        'fp',
        'amount',
        'purchased_at',
        'purchase_timezone',
        'registered_at',
    )
    fields = (*readonly_fields, 'status', 'rejection_reason')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
