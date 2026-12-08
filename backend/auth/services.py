import hashlib
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Literal

from sqlalchemy import delete as sa_delete
from sqlalchemy import func
from sqlalchemy import update as sa_update
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from backend.config import settings
from backend.settings.legal import get_active_legal_document
from backend.survey.services import carry_over_anonymous, delete_for_user
from utils.database.models.auth import (
    AnonymousConsentLog,
    AuthSession,
    ConsentLog,
    InviteToken,
    LegalDocument,
    LoginCode,
    TotpChallenge,
    User,
    UserTotp,
    normalize_email,
)
from utils.database.models.comparison import (
    LEGACY_PARTICIPATION_TERMS_VERSION,
    Comparison,
)
from utils.database.models.utils import as_naive_utc, utc_now
from utils.database.session import get_session
from utils.i18n import SupportedLocale

if TYPE_CHECKING:
    from sqlmodel.ext.asyncio.session import AsyncSession

logger = logging.getLogger("languia")

_LOGIN_CODE_TTL_MINUTES = 10
_INVITE_TOKEN_TTL_HOURS = 24
# Also how long the browser keeps the challenge cookie.
TOTP_CHALLENGE_TTL_MINUTES = 10


@dataclass
class LoginResult:
    """What a successful first factor hands back: a session, or a challenge
    token when the account still has to present its authenticator code."""

    kind: Literal["session", "totp_challenge"]
    token: str
    # No session ever opened before this one. The sign-in form puts its
    # optional questions to a new account once, and after that only asks
    # again while a required one is unanswered.
    first: bool = False


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


async def find_user_by_email(session: "AsyncSession", email: str) -> User | None:
    """The account for an address, whatever the letter case either side."""
    result = await session.exec(
        select(User).where(func.lower(User.email) == normalize_email(email))
    )
    return result.first()


async def request_login_code(email: str) -> str | None:
    """A fresh code for the address, or None when an admin deleted its
    account: such an account has no way in until an admin brings it back."""
    async with get_session() as session:
        user = await find_user_by_email(session, email)
        if user and user.deleted_at is not None:
            return None
        if not user:
            user = User(email=normalize_email(email))
            session.add(user)
            await session.flush()

        await session.execute(
            sa_update(LoginCode)
            .where(LoginCode.user_id == user.id, LoginCode.used_at.is_(None))
            .values(used_at=datetime.now())
        )

        code = f"{secrets.randbelow(10**6):06d}"
        session.add(
            LoginCode(
                user_id=user.id,
                code_hash=_hash(code),
                expires_at=datetime.now() + timedelta(minutes=_LOGIN_CODE_TTL_MINUTES),
            )
        )
        await session.commit()

    return code


async def _create_session(
    session: "AsyncSession",
    user: User,
    ip: str,
    user_agent: str | None,
    anonymous_user_hash: str | None = None,
) -> str:
    """Create the AuthSession for a user that just authenticated (login code or
    invite link) and carry over the acceptance they gave while anonymous.
    Logging in is not an acceptance in itself, and it does not claim any
    conversation either: that is the explicit merge, keyed on the anonymous
    session cookie. Does not commit; caller owns the transaction."""
    user.last_seen_at = datetime.now()
    user.inactivity_warned_at = None

    token = secrets.token_urlsafe(32)
    auth_session = AuthSession(
        user_id=user.id,
        token_hash=_hash(token),
        expires_at=datetime.now() + timedelta(days=settings.AUTH_SESSION_LENGTH_DAYS),
        ip=ip,
        user_agent=user_agent,
    )
    session.add(auth_session)

    if anonymous_user_hash:
        await _associate_anonymous_acceptance(
            session, user, auth_session, anonymous_user_hash
        )
        await carry_over_anonymous(session, anonymous_user_hash, user.id)

    return token


async def _has_confirmed_totp(session: "AsyncSession", user_id: uuid.UUID) -> bool:
    result = await session.exec(
        select(UserTotp.id).where(
            UserTotp.user_id == user_id, UserTotp.confirmed_at.is_not(None)
        )
    )
    return result.first() is not None


async def _open_session_or_challenge(
    session: "AsyncSession",
    user: User,
    ip: str,
    user_agent: str | None,
    anonymous_user_hash: str | None = None,
) -> LoginResult:
    """A user with a confirmed authenticator gets no session yet, only a
    short-lived challenge that `verify_totp_challenge` turns into one.
    Does not commit; caller owns the transaction."""
    # Sessions are revoked, never deleted, so any row at all means the
    # account has signed in before.
    first = (
        await session.exec(
            select(AuthSession.id).where(AuthSession.user_id == user.id).limit(1)
        )
    ).first() is None

    if not await _has_confirmed_totp(session, user.id):
        token = await _create_session(
            session, user, ip, user_agent, anonymous_user_hash
        )
        return LoginResult(kind="session", token=token, first=first)

    token = secrets.token_urlsafe(32)
    session.add(
        TotpChallenge(
            user_id=user.id,
            token_hash=_hash(token),
            expires_at=datetime.now() + timedelta(minutes=TOTP_CHALLENGE_TTL_MINUTES),
        )
    )
    return LoginResult(kind="totp_challenge", token=token, first=first)


async def _associate_anonymous_acceptance(
    session: "AsyncSession",
    user: User,
    auth_session: AuthSession,
    anonymous_user_hash: str,
) -> None:
    """Copy the visitor's own acceptance onto the account they just signed into,
    keeping the original acceptance time rather than asking them again."""
    result = await session.exec(
        select(AnonymousConsentLog)
        .where(AnonymousConsentLog.anonymous_user_hash == anonymous_user_hash)
        .order_by(AnonymousConsentLog.consented_at.desc())
    )
    acceptance = result.first()
    if not acceptance:
        return

    existing = await session.exec(
        select(ConsentLog).where(
            ConsentLog.user_id == user.id,
            ConsentLog.source_anonymous_consent_id == acceptance.id,
        )
    )
    if existing.first():
        return

    session.add(
        ConsentLog(
            user_id=user.id,
            auth_session_id=auth_session.id,
            source_anonymous_consent_id=acceptance.id,
            terms_version=acceptance.terms_version,
            document_id=acceptance.document_id,
            document_hash=acceptance.document_hash,
            language=acceptance.language,
            purpose=acceptance.purpose,
            client_accepted_at=acceptance.client_accepted_at,
            consented_at=acceptance.consented_at,
            associated_at=utc_now(),
            ip="not_collected",
        )
    )


async def verify_login_code(
    email: str,
    code: str,
    ip: str,
    user_agent: str | None,
    anonymous_user_hash: str | None = None,
) -> LoginResult | None:
    async with get_session() as session:
        user = await find_user_by_email(session, email)
        if not user or user.deleted_at is not None:
            return None

        result = await session.exec(
            select(LoginCode).where(
                LoginCode.user_id == user.id,
                LoginCode.code_hash == _hash(code),
                LoginCode.used_at.is_(None),
                LoginCode.expires_at > datetime.now(),
            )
        )
        login_code = result.first()
        if not login_code:
            return None

        login_code.used_at = datetime.now()

        login = await _open_session_or_challenge(
            session, user, ip, user_agent, anonymous_user_hash
        )

        await session.commit()

    return login


async def create_invite(email: str, invited_by: uuid.UUID) -> str:
    async with get_session() as session:
        user = await find_user_by_email(session, email)
        if not user:
            user = User(email=normalize_email(email))
            session.add(user)
            await session.flush()
        elif user.deleted_at is not None:
            # Email is unique, so re-inviting a deleted user must revive
            # their existing row rather than leave it permanently dead, with
            # nothing it held before: no session, no authenticator, and the
            # plain role any invite gives. Their whole auth history goes, not
            # only what is unused, or a previously accepted invite or used
            # login code makes list_users report them as already joined
            # instead of pending on the new invite. The inactivity clock
            # restarts too, or the purge would count the months before the
            # deletion against the new invite.
            await _revoke_user_sessions(session, user.id)
            await drop_user_totp(session, user.id)
            user.deleted_at = None
            user.last_seen_at = datetime.now()
            user.inactivity_warned_at = None
            user.role = "user"
            session.add(user)

            old_invites = await session.exec(
                select(InviteToken).where(InviteToken.user_id == user.id)
            )
            for invite in old_invites.all():
                await session.delete(invite)

            old_codes = await session.exec(
                select(LoginCode).where(LoginCode.user_id == user.id)
            )
            for login_code in old_codes.all():
                await session.delete(login_code)

        token = secrets.token_urlsafe(32)
        session.add(
            InviteToken(
                user_id=user.id,
                invited_by=invited_by,
                token_hash=_hash(token),
                expires_at=datetime.now() + timedelta(hours=_INVITE_TOKEN_TTL_HOURS),
            )
        )
        await session.commit()

    return token


@dataclass
class InviteTokenInfo:
    email: str


async def get_invite_token_info(token: str) -> InviteTokenInfo | None:
    """Read-only check used by the frontend to show an error before the user
    even fills in the consent form. Does not mark the token as used — the
    actual accept_invite() call re-validates everything regardless."""
    async with get_session() as session:
        result = await session.exec(
            select(InviteToken).where(
                InviteToken.token_hash == _hash(token),
                InviteToken.used_at.is_(None),
                InviteToken.expires_at > datetime.now(),
            )
        )
        invite = result.first()
        if not invite:
            return None

        user = await session.get(User, invite.user_id)
        if not user or user.deleted_at is not None:
            return None

        return InviteTokenInfo(email=user.email)


async def accept_invite(
    token: str,
    ip: str,
    user_agent: str | None,
    anonymous_user_hash: str | None = None,
) -> LoginResult | None:
    async with get_session() as session:
        result = await session.exec(
            select(InviteToken).where(
                InviteToken.token_hash == _hash(token),
                InviteToken.used_at.is_(None),
                InviteToken.expires_at > datetime.now(),
            )
        )
        invite = result.first()
        if not invite:
            return None

        user = await session.get(User, invite.user_id)
        if not user or user.deleted_at is not None:
            return None

        invite.used_at = datetime.now()

        login = await _open_session_or_challenge(
            session, user, ip, user_agent, anonymous_user_hash
        )

        await session.commit()

    return login


async def login_with_oidc(
    email: str,
    ip: str,
    user_agent: str | None,
    anonymous_user_hash: str | None = None,
) -> tuple[LoginResult, uuid.UUID] | None:
    """Resolve or create the `User` for an OIDC-authenticated email and mint a
    session, or a TOTP challenge when the account has an authenticator,
    exactly like `verify_login_code` and `accept_invite` do for their flows:
    the provider only stands in for the first factor. An email that already
    has an account — whether created by email code, invite, or admin
    seeding — is reused rather than duplicated, so an admin pre-seeded via
    `ADMIN_EMAILS` lands on their existing admin account on first OIDC login
    with no manual step.

    The address is matched ignoring case: the provider is the authority on
    the mailbox, and may not spell it the way it was typed into `ADMIN_EMAILS`
    or the email form. Returns None for an account an admin deactivated.

    Two first sign-ins with the same address race on the unique index: the
    loser looks the account up again once and lands on the winner's.
    """
    async with get_session() as session:
        user = await find_user_by_email(session, email)
        if not user:
            user = User(email=normalize_email(email))
            session.add(user)
            try:
                await session.flush()
            except IntegrityError:
                await session.rollback()
                user = await find_user_by_email(session, email)
                if not user:
                    raise
        if user.deleted_at is not None:
            return None

        user_id = user.id
        login = await _open_session_or_challenge(
            session, user, ip, user_agent, anonymous_user_hash
        )
        await session.commit()

    return login, user_id


async def get_user_from_token(token: str) -> User | None:
    async with get_session() as session:
        result = await session.exec(
            select(AuthSession).where(
                AuthSession.token_hash == _hash(token),
                AuthSession.expires_at > datetime.now(),
                AuthSession.revoked_at.is_(None),
            )
        )
        auth_session = result.first()
        if not auth_session:
            return None

        user = await session.get(User, auth_session.user_id)
        if not user or user.deleted_at is not None:
            return None

        return user


async def revoke_current_session(token: str) -> None:
    async with get_session() as session:
        result = await session.exec(
            select(AuthSession).where(AuthSession.token_hash == _hash(token))
        )
        auth_session = result.first()
        if auth_session:
            auth_session.revoked_at = datetime.now()
            session.add(auth_session)
            await session.commit()


async def revoke_totp_challenge(token: str) -> None:
    """Spend a half-finished sign-in the visitor walked away from. Marked
    used rather than deleted: its wrong codes still count towards the
    account's hourly cap."""
    async with get_session() as session:
        await session.execute(
            sa_update(TotpChallenge)
            .where(
                TotpChallenge.token_hash == _hash(token),
                TotpChallenge.used_at.is_(None),
            )
            .values(used_at=datetime.now())
        )
        await session.commit()


async def revoke_all_user_sessions(user_id: uuid.UUID) -> None:
    async with get_session() as session:
        await session.execute(
            sa_update(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now())
        )
        await session.commit()


async def _revoke_other_user_sessions(
    session: "AsyncSession", user_id: uuid.UUID, keep_token: str
) -> None:
    """Does not commit; caller owns the transaction."""
    await session.execute(
        sa_update(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.token_hash != _hash(keep_token),
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now())
    )


async def _revoke_user_sessions(session: "AsyncSession", user_id: uuid.UUID) -> None:
    """Does not commit; caller owns the transaction."""
    await session.execute(
        sa_update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now())
    )


async def revoke_user_access(
    session: "AsyncSession", user_id: uuid.UUID, *, keep_invites: bool = False
) -> None:
    """Close every way into the account: live sessions, unused email codes
    and unused invite links. For an account that is deleted, revived, has its
    authenticator reset, or changes role or address, so that no token from
    before acts on what the account has become.

    A role change keeps the invites: the panel only invites plain users, so
    an admin is added by inviting them and then changing the role, and the
    link still goes to the right person. Does not commit."""
    await _revoke_user_sessions(session, user_id)
    await session.execute(
        sa_update(LoginCode)
        .where(LoginCode.user_id == user_id, LoginCode.used_at.is_(None))
        .values(used_at=datetime.now())
    )
    if not keep_invites:
        await session.execute(
            sa_delete(InviteToken).where(
                InviteToken.user_id == user_id, InviteToken.used_at.is_(None)
            )
        )


async def drop_user_totp(session: "AsyncSession", user_id: uuid.UUID) -> None:
    """Forget the authenticator and any sign-in waiting on it. Does not commit."""
    await session.execute(
        sa_delete(TotpChallenge).where(TotpChallenge.user_id == user_id)
    )
    await session.execute(sa_delete(UserTotp).where(UserTotp.user_id == user_id))


async def record_user_consent(
    user_id: uuid.UUID,
    document: LegalDocument,
    locale: SupportedLocale,
    accepted_at: datetime,
    auth_session_token: str | None,
) -> None:
    async with get_session() as session:
        auth_session_id = None
        if auth_session_token:
            result = await session.exec(
                select(AuthSession).where(
                    AuthSession.token_hash == _hash(auth_session_token),
                    AuthSession.user_id == user_id,
                    AuthSession.revoked_at.is_(None),
                )
            )
            auth_session = result.first()
            auth_session_id = auth_session.id if auth_session else None

        session.add(
            ConsentLog(
                user_id=user_id,
                auth_session_id=auth_session_id,
                document_id=document.id,
                terms_version=document.version,
                document_hash=document.content_hash,
                language=locale,
                client_accepted_at=as_naive_utc(accepted_at),
                ip="not_collected",
            )
        )
        await session.commit()


async def record_anonymous_consent(
    anonymous_user_hash: str,
    document: LegalDocument,
    locale: SupportedLocale,
    accepted_at: datetime,
) -> None:
    async with get_session() as session:
        session.add(
            AnonymousConsentLog(
                anonymous_user_hash=anonymous_user_hash,
                document_id=document.id,
                terms_version=document.version,
                document_hash=document.content_hash,
                language=locale,
                client_accepted_at=as_naive_utc(accepted_at),
            )
        )
        await session.commit()


async def _latest_terms_consent(
    user_id: uuid.UUID | None, anonymous_user_hash: str | None
) -> ConsentLog | AnonymousConsentLog | None:
    async with get_session() as session:
        if user_id:
            # Rows written before versioned documents have no document to
            # compare against, so they cannot answer either question.
            result = await session.exec(
                select(ConsentLog)
                .where(
                    ConsentLog.user_id == user_id,
                    ConsentLog.document_id.is_not(None),
                )
                .order_by(ConsentLog.consented_at.desc())
            )
        else:
            result = await session.exec(
                select(AnonymousConsentLog)
                .where(AnonymousConsentLog.anonymous_user_hash == anonymous_user_hash)
                .order_by(AnonymousConsentLog.consented_at.desc())
            )
        return result.first()


def _terms_status(record: ConsentLog | AnonymousConsentLog | None) -> dict:
    if not record:
        return {"terms": None}
    return {
        "terms": {
            "version": record.terms_version,
            "content_hash": record.document_hash,
            "locale": record.language,
            "accepted_at": record.consented_at,
        }
    }


async def get_consent_status(user_id: uuid.UUID) -> dict:
    return _terms_status(await _latest_terms_consent(user_id, None))


async def get_anonymous_consent_status(anonymous_user_hash: str) -> dict:
    return _terms_status(await _latest_terms_consent(None, anonymous_user_hash))


async def get_current_terms_acceptance_version(
    *, user_id: uuid.UUID | None, anonymous_user_hash: str
) -> str | None:
    """Version of the terms in force that this visitor has accepted, if any.

    Returns the legacy marker when nothing is published: there is then nothing
    to accept, and gating on it would lock everyone out, including the
    administrator who has to publish the missing document.
    """
    record = await _latest_terms_consent(user_id, anonymous_user_hash)
    if record:
        document = await get_active_legal_document("terms")
        if document and record.document_id == document.id:
            return document.version
    # "Is anything published" is answered in the default language only. Retiring
    # the French terms while another language stays published would open the
    # gate for everyone. Only French is seeded today.
    if not await get_active_legal_document("terms"):
        return LEGACY_PARTICIPATION_TERMS_VERSION
    return None


async def has_current_terms_acceptance(
    *, user_id: uuid.UUID | None, anonymous_user_hash: str
) -> bool:
    return (
        await get_current_terms_acceptance_version(
            user_id=user_id, anonymous_user_hash=anonymous_user_hash
        )
        is not None
    )


ERASED_IP = "erased"
# A reserved domain: only an erased account carries it.
ERASED_EMAIL_DOMAIN = "@deleted.invalid"


async def erase_user_account(user_id: uuid.UUID) -> None:
    """Cut every link between a person and what they left behind.

    The conversations stay, because they are published in the research
    datasets under the terms accepted when they were held. What goes is
    everything that points back at someone: the account address, the session
    trail, and the three identifiers each comparison carries. The acceptance
    proof survives without its address, since it is the record of a legal
    obligation rather than a trace of the person.
    """
    now = datetime.now()
    async with get_session() as session:
        user = await session.get(User, user_id)
        # An account an admin removed is only marked deleted: it still holds
        # its address and everything below.
        if not user or user.email.endswith(ERASED_EMAIL_DOMAIN):
            return

        await session.execute(
            sa_update(AuthSession)
            .where(AuthSession.user_id == user_id)
            .values(revoked_at=now, ip=ERASED_IP, user_agent=None)
        )
        await session.execute(
            sa_update(ConsentLog)
            .where(ConsentLog.user_id == user_id)
            .values(ip=ERASED_IP)
        )
        await session.execute(
            sa_update(Comparison)
            .where(Comparison.user_id == user_id)
            .values(
                user_id=None,
                ip=ERASED_IP,
                visitor_id=None,
                anonymous_user_hash=None,
            )
        )
        # Survey answers are the most personal rows an account carries, and
        # unlike conversations they were never offered for publication under
        # the research terms, so they are deleted outright rather than
        # anonymised.
        await delete_for_user(session, user_id)
        await session.execute(sa_delete(LoginCode).where(LoginCode.user_id == user_id))
        await session.execute(
            sa_delete(InviteToken).where(InviteToken.user_id == user_id)
        )
        await drop_user_totp(session, user_id)

        # The row itself stays: the consent logs point at it, and it is what
        # stops a new sign-in from reviving the erased account.
        user.email = f"deleted-{user.id}{ERASED_EMAIL_DOMAIN}"
        user.deleted_at = user.deleted_at or now
        session.add(user)
        await session.commit()
