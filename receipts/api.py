from django.core.paginator import InvalidPage
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_GET

from .services import ReceiptInfo, list_receipts


@require_GET
def receipts_api(request):
    if not request.user.is_authenticated:
        return JsonResponse({'detail': 'Требуется вход.'}, status=401)
    try:
        page = list_receipts(request.user, request.GET.get('page', 1))
    except InvalidPage:
        return JsonResponse({'detail': 'Страница не найдена.'}, status=404)

    def link(number):
        return f'{reverse("receipts-api")}?page={number}' if number else None

    return JsonResponse(
        {
            'count': page.count,
            'next': link(page.next),
            'previous': link(page.previous),
            'results': [item.model_dump(mode='json') for item in page.results],
        }
    )


def json_response(description, schema):
    return {
        'description': description,
        'content': {'application/json': {'schema': schema}},
    }


@require_GET
def openapi(request):
    receipt = ReceiptInfo.model_json_schema(
        mode='serialization', ref_template='#/components/schemas/{model}'
    )
    schemas = receipt.pop('$defs', {})
    schemas['ReceiptInfo'] = receipt
    page_link = {'type': ['string', 'null'], 'format': 'uri-reference'}
    page = {
        'type': 'object',
        'required': ['count', 'next', 'previous', 'results'],
        'properties': {
            'count': {'type': 'integer'},
            'next': page_link,
            'previous': page_link,
            'results': {
                'type': 'array',
                'items': {'$ref': '#/components/schemas/ReceiptInfo'},
            },
        },
    }
    error = {
        'type': 'object',
        'required': ['detail'],
        'properties': {'detail': {'type': 'string'}},
    }
    return JsonResponse(
        {
            'openapi': '3.1.0',
            'info': {'title': 'Чек на удачу', 'version': '1.0.0'},
            'components': {
                'schemas': schemas,
                'securitySchemes': {
                    'session': {'type': 'apiKey', 'in': 'cookie', 'name': 'sessionid'}
                },
            },
            'paths': {
                reverse('receipts-api'): {
                    'get': {
                        'summary': 'Чеки текущего пользователя',
                        'security': [{'session': []}],
                        'parameters': [
                            {
                                'name': 'page',
                                'in': 'query',
                                'schema': {
                                    'type': 'integer',
                                    'minimum': 1,
                                    'default': 1,
                                },
                            }
                        ],
                        'responses': {
                            '200': json_response('Страница истории, до 10 чеков', page),
                            '401': json_response('Требуется вход', error),
                            '404': json_response('Страница не найдена', error),
                        },
                    }
                }
            },
        }
    )
