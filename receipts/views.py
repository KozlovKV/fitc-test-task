from zoneinfo import available_timezones

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import InvalidPage
from django.http import Http404, JsonResponse
from django.views.generic import TemplateView
from pydantic import ValidationError

from .services import ReceiptError, ReceiptInput, list_receipts, register_receipt


class ReceiptListView(LoginRequiredMixin, TemplateView):
    template_name = 'receipts/list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            context['page'] = list_receipts(
                self.request.user, self.request.GET.get('page', 1)
            )
        except InvalidPage as exc:
            raise Http404('Страница не найдена') from exc
        return context


class ReceiptCreateView(LoginRequiredMixin, TemplateView):
    template_name = 'receipts/new.html'

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            **kwargs,
            zones=sorted(available_timezones()),
            period=f'Покупки с {settings.PROMO_START:%d.%m.%Y %H:%M} до {settings.PROMO_END:%d.%m.%Y %H:%M} МСК (конец не включён).',
        )

    def post(self, request):
        try:
            receipt = register_receipt(
                request.user, ReceiptInput.model_validate(request.POST.dict())
            )
        except ValidationError as exc:
            errors = {}
            for issue in exc.errors(include_input=False):
                field = issue['loc'][0]
                if issue['type'] == 'missing':
                    message = 'Заполните поле.'
                elif field in ('fn', 'fd', 'fp'):
                    message = 'Введите от 1 до 32 цифр.'
                elif field == 'amount':
                    message = 'Введите сумму от 1000 ₽ с точностью до копеек.'
                else:
                    message = 'Проверьте значение поля.'
                errors[field] = message
            return JsonResponse({'errors': errors}, status=400)
        except ReceiptError as exc:
            return JsonResponse(
                {'errors': {exc.field: str(exc)}},
                status=409 if exc.field == 'form' else 400,
            )
        return JsonResponse({'id': receipt.id, 'status': receipt.status}, status=201)
