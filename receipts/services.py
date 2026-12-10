from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import TextChoices
from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime

from .models import Receipt, ReceiptStatus

FiscalNumber = Annotated[str, Field(pattern=r'^[0-9]{1,32}$')]


class ReceiptInput(BaseModel):
    fn: FiscalNumber
    fd: FiscalNumber
    fp: FiscalNumber
    amount: Decimal = Field(ge=1000, decimal_places=2, max_digits=12)
    purchased_at: NaiveDatetime
    purchase_timezone: str = Field(min_length=1, max_length=64)


class ReceiptInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fn: str
    fd: str
    fp: str
    amount: Decimal
    purchased_at: datetime
    purchase_timezone: str
    registered_at: datetime
    status: ReceiptStatus
    rejection_reason: str

    @property
    def status_label(self):
        return self.status.label

    @property
    def local_purchase(self):
        return self.purchased_at.astimezone(ZoneInfo(self.purchase_timezone)).strftime(
            '%d.%m.%Y %H:%M'
        )

    @property
    def registered_msk(self):
        return self.registered_at.astimezone(ZoneInfo('Europe/Moscow')).strftime(
            '%d.%m.%Y %H:%M'
        )


class ReceiptPage(BaseModel):
    count: int
    number: int
    pages: int
    next: int | None
    previous: int | None
    results: list[ReceiptInfo]


class ReceiptError(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field


def purchase_instant(data: ReceiptInput) -> datetime:
    try:
        zone = ZoneInfo(data.purchase_timezone)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise ReceiptError(
            'purchase_timezone', 'Выберите часовой пояс из списка.'
        ) from exc
    local = data.purchased_at
    candidates = set()
    for fold in (0, 1):
        instant = local.replace(tzinfo=zone, fold=fold).astimezone(UTC)
        if instant.astimezone(zone).replace(tzinfo=None) == local:
            candidates.add(instant)
    if len(candidates) != 1:
        raise ReceiptError(
            'purchased_at', 'Время неоднозначно или отсутствует из-за перевода часов.'
        )
    instant = candidates.pop()
    if not settings.PROMO_START <= instant < settings.PROMO_END:
        raise ReceiptError('purchased_at', 'Дата покупки вне периода акции.')
    return instant


def register_receipt(owner, data: ReceiptInput) -> ReceiptInfo:
    instant = purchase_instant(data)
    try:
        with transaction.atomic():
            receipt = Receipt.objects.create(
                owner=owner,
                **data.model_dump(exclude={'purchased_at'}),
                purchased_at=instant,
            )
    except IntegrityError as exc:
        if exc.__cause__.diag.constraint_name != 'receipt_unique_fiscal_identity':
            raise
        raise ReceiptError('form', 'Этот чек уже зарегистрирован.') from exc
    return ReceiptInfo.model_validate(receipt)


class SortColumn(TextChoices):
    PURCHASE = 'purchased_at', 'Дата покупки'
    STATUS = 'status', 'Статус'
    AMOUNT = 'amount', 'Сумма чека'
    REGISTRATION = 'registered_at', 'Дата регистрации'


def list_receipts(
    owner,
    number,
    *,
    column: SortColumn = SortColumn.REGISTRATION,
    descending: bool = True,
) -> ReceiptPage:
    prefix = '-' if descending else ''
    receipts = Receipt.objects.filter(owner=owner).order_by(
        f'{prefix}{column.value}', f'{prefix}pk'
    )
    paginator = Paginator(receipts, 10)
    page = paginator.page(number)
    return ReceiptPage(
        count=paginator.count,
        number=page.number,
        pages=paginator.num_pages,
        next=page.next_page_number() if page.has_next() else None,
        previous=page.previous_page_number() if page.has_previous() else None,
        results=[ReceiptInfo.model_validate(item) for item in page],
    )
