from typing import ClassVar

from django.conf import settings
from django.db import models


class ReceiptStatus(models.TextChoices):
    PENDING = 'pending', 'На проверке'
    ACCEPTED = 'accepted', 'Принят'
    REJECTED = 'rejected', 'Отклонён'
    WON = 'won', 'Вы выиграли'


class ReceiptStatusField(models.CharField):
    def db_type(self, connection):
        return 'receipt_status'


class Receipt(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    fn = models.CharField('ФН', max_length=32)
    fd = models.CharField('ФД', max_length=32)
    fp = models.CharField('ФП', max_length=32)
    purchased_at = models.DateTimeField('Время покупки')
    purchase_timezone = models.CharField('Часовой пояс', max_length=64)
    amount = models.DecimalField('Сумма', max_digits=12, decimal_places=2)
    status = ReceiptStatusField(
        'Статус', choices=ReceiptStatus, default=ReceiptStatus.PENDING, max_length=8
    )
    rejection_reason = models.TextField('Причина отказа', blank=True)
    registered_at = models.DateTimeField('Дата регистрации', auto_now_add=True)

    class Meta:
        ordering: ClassVar = ['-registered_at', '-pk']
        verbose_name = 'чек'
        verbose_name_plural = 'чеки'
        constraints: ClassVar = [
            models.UniqueConstraint(
                fields=['fn', 'fd', 'fp'], name='receipt_unique_fiscal_identity'
            ),
            models.CheckConstraint(
                condition=models.Q(amount__gte=1000), name='receipt_minimum_amount'
            ),
            models.CheckConstraint(
                condition=~models.Q(status='rejected')
                | models.Q(rejection_reason__regex=r'\S'),
                name='receipt_rejection_reason',
            ),
        ]

    def __str__(self):
        return f'{self.fn} / {self.fd} / {self.fp}'
