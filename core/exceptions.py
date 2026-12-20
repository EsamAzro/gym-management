from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler


class BaseAppError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Application error."
    default_code = "app_error"


class BadRequestError(BaseAppError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "bad_request"


class ForbiddenError(BaseAppError):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "forbidden"


class NotFoundError(BaseAppError):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = "not_found"


class ConflictError(BaseAppError):
    status_code = status.HTTP_409_CONFLICT
    default_code = "conflict"


def error_response(*, status_code, message, code="error", details=None):
    payload = {
        "error": {
            "code": code,
            "message": str(message),
        }
    }
    if details is not None:
        payload["error"]["details"] = details
    return Response(payload, status=status_code)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return response

    code = getattr(exc, "default_code", "error")
    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        message = detail["detail"]
        details = None
    else:
        message = "Validation error."
        details = detail

    return error_response(
        status_code=response.status_code,
        message=message,
        code=code,
        details=details,
    )