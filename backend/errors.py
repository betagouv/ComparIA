from typing import TYPE_CHECKING, Literal

from fastapi import HTTPException, status
from fastapi.responses import JSONResponse

from utils.database.models import BotPos, ErrorCode

if TYPE_CHECKING:
    from utils.dataset.reservation import ReserveBlock

# The detail of the 409 for a release the partner may already have: the admin
# panel tells it from a ReserveBlock by this value.
PARTNER_HAS_IT = "partner_has_it"

# from enum import StrEnum
# TODO raise errors with error keys and add i18n on front
# class Errors(StrEnum):
#     RATE_LIMITED = "rate_limited"  # "Vous avez trop sollicité les modèles parmi les plus onéreux, veuillez réessayer dans quelques heures. Vous pouvez toujours solliciter des modèles plus petits."


class ContextTooLongError(ValueError):
    """Raised when the context window of a model is exceeded."""

    def __str__(self):
        return "Context too long."


class UnavailableLLMsSelectionError(ValueError):
    """Raised when a custom selection names an LLM nobody may pick: unknown,
    disabled, or locked out of custom mode."""


class NoValidPairError(ValueError):
    """Raised when a selection mode cannot draw two different models that
    its pairing rule allows."""


class EmptyResponseError(RuntimeError):
    """Raised when a model API returns an empty response."""

    def __init__(self, response=None, *args: object) -> None:
        super().__init__(*args)
        self.response = response

    def __str__(self):
        msg = "Empty response"
        return msg


class ChatError(RuntimeError):
    """Raised when an error occurs during chat.

    `message` is one of the fixed codes from `error_code()`, not the provider's
    own wording: it is sent to the browser and stored on the comparison, and a
    provider error string would tell a voter which model they are voting for.
    """

    message: ErrorCode
    pos: BotPos
    is_timeout: bool

    def __init__(
        self, message: ErrorCode, pos: BotPos, is_timeout: bool = False
    ) -> None:
        super().__init__(message)
        self.message = message
        self.pos = pos
        self.is_timeout = is_timeout

    def __str__(self):
        return self.message


class AnonymousRequiredError(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="anonymous_required"
        )


class AuthRequiredError(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="auth_required"
        )


# Used in middleware, can't raise HTTPException
AUTH_REQUIRED_RESPONSE = JSONResponse(
    {"detail": "auth_required"}, status_code=status.HTTP_401_UNAUTHORIZED
)


class TotpSetupRequiredError(HTTPException):
    """An admin who has not enrolled an authenticator yet."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN, detail="totp_setup_required"
        )


class TotpSecretUnreadableError(HTTPException):
    """An enrolled secret that no configured encryption key opens. Not the
    caller's doing: the operator dropped a key too early."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="totp_secret_unreadable",
        )


class RoleRequiredError(HTTPException):
    def __init__(self, role: str = "admin") -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN, detail=f"{role}_required"
        )


class LogoRejectedError(HTTPException):
    """The upload is not a logo we can store: wrong type, too big, or not an image."""

    def __init__(
        self, reason: Literal["logo_unsupported_type", "logo_too_large", "logo_invalid"]
    ) -> None:
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST, detail=reason)


class ActivityQueryTimeoutError(HTTPException):
    """An admin activity query that ran past its statement timeout. The admin
    can narrow the period or the filters and try again."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="activity_query_timeout",
        )


class ReserveBlockedError(HTTPException):
    """A comparison that cannot go to a partner. The detail is the reason, as
    utils/dataset/reservation.py names it."""

    def __init__(self, reason: "ReserveBlock") -> None:
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=reason)


class UnreserveUnconfirmedError(HTTPException):
    """Unreserving what the partner may already have, unconfirmed: the page
    asks the admin, then sends the request again."""

    def __init__(self) -> None:
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=PARTNER_HAS_IT)


class MatomoNeedsUrlAndSiteIdError(HTTPException):
    """Audience measurement switched on without both an address and a site id."""

    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="matomo_needs_url_and_site_id",
        )
