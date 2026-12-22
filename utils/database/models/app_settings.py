import re
import uuid
from typing import Annotated, Literal
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import StringConstraints, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError
from sqlalchemy import LargeBinary
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel, String

from utils.i18n import (
    DEFAULT_ENABLED_LOCALES,
    DEFAULT_LOCALE,
    SupportedLocale,
    TranslatableRaw,
)
from utils.validation import Translatable, is_secure_url

from .publish import PublishFrequency
from .utils import AutoDatetime, logo_version

PRIMARY_COLOR_LIGHT_DEFAULT = "#6464F3"
PRIMARY_COLOR_DARK_DEFAULT = "#9898F8"
SECONDARY_COLOR_LIGHT_DEFAULT = "#FF9575"
SECONDARY_COLOR_DARK_DEFAULT = "#FFCC00"

# Fonts shipped with the frontend, by key. Marianne is the French state's
# font, reserved for its services: an instance starts on a neutral one.
InstanceFont = Literal[
    "marianne", "inter", "source_sans_3", "atkinson_hyperlegible", "lora", "aleo"
]
FONT_DEFAULT: InstanceFont = "inter"
# What an email names, since a mail app has none of the files: the font if
# the reader happens to have it, then Arial.
FONT_STACKS: dict[InstanceFont, str] = {
    "marianne": "Marianne, Arial, Helvetica, sans-serif",
    "inter": "Inter, Arial, Helvetica, sans-serif",
    "source_sans_3": "'Source Sans 3', Arial, Helvetica, sans-serif",
    "atkinson_hyperlegible": "'Atkinson Hyperlegible', Arial, Helvetica, sans-serif",
    "lora": "Lora, Georgia, serif",
    "aleo": "Aleo, Georgia, serif",
}

_HEX_COLOR_LENGTH = 7
_HOMEPAGE_URL_MAX_LENGTH = 2_048
_MATOMO_URL_MAX_LENGTH = 2_048
_MATOMO_SITE_ID_MAX_LENGTH = 32
_MATOMO_URL_FORBIDDEN = set("'\"<>\\`")
# Plain http is only for a Matomo on the admin's own machine.
_MATOMO_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
# Largest value a Postgres INTEGER column holds; past it the update fails.
_INT_MAX = 2_147_483_647


def _normalize_hex_color(value: object) -> str:
    if not isinstance(value, str) or len(value) != _HEX_COLOR_LENGTH:
        raise ValueError("Color must use the #RRGGBB format")
    if value[0] != "#" or any(
        char not in "0123456789abcdefABCDEF" for char in value[1:]
    ):
        raise ValueError("Color must use the #RRGGBB format")
    return value.upper()


def _relative_luminance(color: str) -> float:
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in channels
    ]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast_ratio(first: str, second: str) -> float:
    lighter, darker = sorted(
        (_relative_luminance(first), _relative_luminance(second)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


def _normalize_homepage_url(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Homepage URL must be a string")

    url = value.strip()
    if not url:
        return None
    if len(url) > _HOMEPAGE_URL_MAX_LENGTH:
        raise ValueError("Homepage URL must not exceed 2048 characters")
    if any(character.isspace() or ord(character) < 32 for character in url):
        raise ValueError(
            "Homepage URL must not contain whitespace or control characters"
        )

    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.hostname is None
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("Homepage URL must be an absolute HTTPS URL")
    return url


def _empty_as_none(value: object) -> object:
    if isinstance(value, str):
        value = value.strip()
    return value or None


def _normalize_matomo_url(value: object) -> str | None:
    url = _empty_as_none(value)
    if url is None:
        return None
    invalid = PydanticCustomError(
        "matomo_url_invalid",
        "The Matomo address must be https with a host and an optional path, "
        "with no query, fragment, user name or password (http only on localhost)",
    )
    if (
        not isinstance(url, str)
        or len(url) > _MATOMO_URL_MAX_LENGTH
        or any(character.isspace() or ord(character) < 32 for character in url)
        # The address is written into an inline script and an HTML attribute
        # on every page, so it carries nothing that could close either.
        or any(character in _MATOMO_URL_FORBIDDEN for character in url)
    ):
        raise invalid
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        parsed.port
    except ValueError:
        raise invalid
    secure = parsed.scheme == "https" or (
        parsed.scheme == "http" and hostname in _MATOMO_LOCAL_HOSTS
    )
    # A bare "?" or "#" leaves query and fragment empty, so look for them too.
    if (
        not secure
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
        or "?" in url
        or "#" in url
    ):
        raise invalid
    return url.rstrip("/")


def _normalize_matomo_site_id(value: object) -> str | None:
    site_id = _empty_as_none(value)
    if site_id is None:
        return None
    if (
        not isinstance(site_id, str)
        or len(site_id) > _MATOMO_SITE_ID_MAX_LENGTH
        or not re.fullmatch(r"[0-9]+", site_id)
    ):
        raise PydanticCustomError(
            "matomo_site_id_invalid", "The Matomo site id must be digits only"
        )
    return site_id


# One arena home text, in one locale. Long enough for a sentence, short
# enough to stay a heading.
HomeText = Annotated[str, StringConstraints(max_length=200)]
# The banner above the home, inline Markdown: a few sentences at most.
HomeBanner = Annotated[str, StringConstraints(max_length=1000)]
# 'info' is a card in the brand colours, 'warning' a strip in the alert ones.
HomeBannerStyle = Literal["info", "warning"]


class AppSettings(SQLModel, table=True):
    """Singleton row (id=1) holding product settings editable from the admin panel."""

    __tablename__ = "app_settings"

    id: int = Field(default=1, primary_key=True)
    auth_access_policy: str = Field(default="anonymous_first")
    auth_domain_allowlist: Annotated[list[str], Field(sa_type=JSONB)] = []
    votes_objective: int = Field(default=300_000)
    # Leaderboard thresholds. A model needs this many decisive votes to be
    # ranked at all, and is shown only if its rank could move by at most
    # ranking_max_rank_spread places either way. Small instances relax them to
    # show something while votes come in.
    ranking_min_votes: int = Field(default=0)
    ranking_max_rank_spread: int = Field(default=30)
    # How long a dismissed or unanswered after_vote question stays quiet before
    # it may be shown again. Instance-tunable rather than a constant: an
    # instance running a short campaign wants a shorter gap than one running
    # for a year.
    survey_reask_after_days: int = Field(default=7)
    # Shown models whose rank could move by more than this many places are
    # greyed out. At ranking_max_rank_spread or above, none is.
    ranking_grey_rank_spread: int = Field(default=30)
    platform_name: str = Field(default="Compar:IA")
    legal_presentation: Annotated[dict | None, Field(sa_type=JSONB)] = None
    informational_legal_pages: Annotated[
        dict, Field(sa_type=JSONB, default_factory=dict)
    ]
    # Off until an instance whose law asks for cookie consent turns it on.
    cookie_banner_enabled: bool = Field(default=False)
    cookie_banner: Annotated[dict | None, Field(sa_type=JSONB)] = None
    # Audience measurement: None follows the MATOMO_URL and MATOMO_ID the
    # frontend server was deployed with, False turns it off whatever they say,
    # True measures with the address and site id below. Off keeps them, so On
    # again needs no retyping.
    matomo_enabled: bool | None = Field(default=None)
    matomo_url: str | None = Field(default=None, max_length=_MATOMO_URL_MAX_LENGTH)
    matomo_site_id: str | None = Field(
        default=None, max_length=_MATOMO_SITE_ID_MAX_LENGTH
    )
    primary_color_light: str = Field(default=PRIMARY_COLOR_LIGHT_DEFAULT, max_length=7)
    primary_color_dark: str = Field(default=PRIMARY_COLOR_DARK_DEFAULT, max_length=7)
    secondary_color_light: str = Field(
        default=SECONDARY_COLOR_LIGHT_DEFAULT, max_length=7
    )
    secondary_color_dark: str = Field(
        default=SECONDARY_COLOR_DARK_DEFAULT, max_length=7
    )
    heading_font: Annotated[InstanceFont, Field(sa_type=String)] = FONT_DEFAULT
    text_font: Annotated[InstanceFont, Field(sa_type=String)] = FONT_DEFAULT
    homepage_url: str | None = Field(default=None, max_length=_HOMEPAGE_URL_MAX_LENGTH)
    # Arena home wording, keyed by locale. A locale left out takes the text of
    # the closest locale written, as pick_translation does, then the built-in one.
    home_title: Annotated[TranslatableRaw[str], Field(sa_type=JSONB)] = {}
    home_prompt_placeholder: Annotated[TranslatableRaw[str], Field(sa_type=JSONB)] = {}
    # No built-in text: with no locale written, the home shows no banner.
    home_banner: Annotated[TranslatableRaw[str], Field(sa_type=JSONB)] = {}
    home_banner_style: Annotated[HomeBannerStyle, Field(sa_type=String)] = "warning"
    # When the publish run fires. 'off' until an instance asks for one.
    publish_frequency: Annotated[PublishFrequency, Field(sa_type=String)] = "off"
    publish_hour: int = Field(default=3)
    publish_timezone: str = Field(default="UTC", max_length=64)
    # Whether the raw dataset carries a pseudonymous voter id per comparison,
    # see utils/dataset/voters.py. Off until an instance decides to, since it
    # lets whoever holds the raw dataset link one person's conversations.
    dataset_voter_ids: bool = Field(default=False)
    # Key of the voter pseudonyms, encrypted like every other secret at rest.
    # Made the first time a raw dataset is built with voter ids, then kept so
    # a voter has the same id from one publication to the next. Never sent to
    # the admin panel.
    dataset_voter_key_encrypted: Annotated[bytes | None, Field(sa_type=LargeBinary)] = (
        None
    )
    logo: Annotated[bytes | None, Field(sa_type=LargeBinary)] = None
    logo_content_type: str | None = None
    enabled_locales: Annotated[list[SupportedLocale], Field(sa_type=JSONB)] = list(
        DEFAULT_ENABLED_LOCALES
    )
    default_locale: Annotated[SupportedLocale, Field(sa_type=String)] = DEFAULT_LOCALE
    auth_methods: Annotated[list[str], Field(sa_type=JSONB)] = list(["email_code"])
    oidc_issuer: str | None = None
    oidc_client_id: str | None = None
    oidc_client_secret_encrypted: Annotated[
        bytes | None, Field(sa_type=LargeBinary)
    ] = None
    oidc_scopes: Annotated[list[str], Field(sa_type=JSONB)] = list(["openid", "email"])
    oidc_button_label: str | None = None
    oidc_button_logo: Annotated[bytes | None, Field(sa_type=LargeBinary)] = None
    oidc_button_logo_content_type: str | None = None
    # Outcome of the last "test connection": passed, the reason if not, when,
    # and the fingerprint of the provider config it was run against.
    oidc_connection_test: Annotated[dict | None, Field(sa_type=JSONB)] = None
    updated_at: AutoDatetime
    updated_by: uuid.UUID | None = Field(default=None, foreign_key="auth_user.id")

    @property
    def logo_version(self) -> str | None:
        return logo_version(self.logo)


class OIDCConnectionTest(SQLModel):
    """The last connection test, when it was run on the config in force."""

    passed: bool
    # Named failure, None when it passed.
    reason: str | None = None
    tested_at: str


class AppSettingsPublic(SQLModel):
    auth_access_policy: Literal["anonymous_first", "sign_in_required"]
    auth_domain_allowlist: list[str]
    votes_objective: int
    ranking_min_votes: int
    ranking_max_rank_spread: int
    survey_reask_after_days: int
    ranking_grey_rank_spread: int
    platform_name: str
    primary_color_light: str
    primary_color_dark: str
    secondary_color_light: str
    secondary_color_dark: str
    heading_font: InstanceFont
    text_font: InstanceFont
    homepage_url: str | None
    home_title: TranslatableRaw[str]
    home_prompt_placeholder: TranslatableRaw[str]
    home_banner: TranslatableRaw[str]
    home_banner_style: HomeBannerStyle
    publish_frequency: PublishFrequency
    publish_hour: int
    publish_timezone: str
    dataset_voter_ids: bool
    cookie_banner_enabled: bool
    matomo_enabled: bool | None
    matomo_url: str | None
    matomo_site_id: str | None
    has_custom_logo: bool
    logo_version: str | None = None
    enabled_locales: list[SupportedLocale]
    default_locale: SupportedLocale
    auth_methods: list[str]
    oidc_issuer: str | None
    oidc_client_id: str | None
    oidc_has_client_secret: bool
    oidc_scopes: list[str]
    oidc_button_label: str | None
    oidc_has_button_logo: bool
    oidc_button_logo_content_type: str | None
    oidc_connection_test: OIDCConnectionTest | None = None
    updated_at: str
    updated_by: uuid.UUID | None = None


_VALID_AUTH_METHODS = frozenset({"email_code", "oidc"})


class AppSettingsPatch(SQLModel):
    auth_access_policy: Literal["anonymous_first", "sign_in_required"] | None = None
    auth_domain_allowlist: list[str] | None = None
    votes_objective: int | None = None
    ranking_min_votes: int | None = Field(default=None, ge=0, le=_INT_MAX)
    ranking_max_rank_spread: int | None = Field(default=None, ge=0, le=_INT_MAX)
    survey_reask_after_days: int | None = Field(default=None, ge=0, le=365)
    ranking_grey_rank_spread: int | None = Field(default=None, ge=0, le=_INT_MAX)
    platform_name: str | None = None
    primary_color_light: str | None = None
    primary_color_dark: str | None = None
    secondary_color_light: str | None = None
    secondary_color_dark: str | None = None
    heading_font: InstanceFont | None = None
    text_font: InstanceFont | None = None
    homepage_url: str | None = Field(default=None, max_length=_HOMEPAGE_URL_MAX_LENGTH)
    home_title: Translatable[HomeText] | None = None
    home_prompt_placeholder: Translatable[HomeText] | None = None
    home_banner: Translatable[HomeBanner] | None = None
    home_banner_style: HomeBannerStyle | None = None
    enabled_locales: list[SupportedLocale] | None = None
    default_locale: SupportedLocale | None = None
    publish_frequency: PublishFrequency | None = None
    publish_hour: int | None = Field(default=None, ge=0, le=23)
    publish_timezone: str | None = Field(default=None, max_length=64)
    dataset_voter_ids: bool | None = None
    cookie_banner_enabled: bool | None = None
    matomo_enabled: bool | None = None
    matomo_url: str | None = None
    matomo_site_id: str | None = None
    auth_methods: list[str] | None = None
    oidc_issuer: str | None = None
    oidc_client_id: str | None = None
    oidc_client_secret: str | None = None
    oidc_scopes: list[str] | None = None
    oidc_button_label: str | None = None

    @field_validator("auth_methods")
    @classmethod
    def validate_auth_methods(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        if not value:
            raise ValueError("At least one auth method must be enabled")
        unknown = sorted(set(value) - _VALID_AUTH_METHODS)
        if unknown:
            raise ValueError(f"Unknown auth methods: {', '.join(unknown)}")
        return value

    @field_validator("oidc_issuer")
    @classmethod
    def validate_oidc_issuer(cls, value: str | None) -> str | None:
        # The id_token signature is not verified: TLS is what protects the
        # exchange with the provider.
        if value and not is_secure_url(value):
            raise ValueError(
                "The OIDC issuer must be an https URL (http only on localhost)"
            )
        return value

    @field_validator("oidc_scopes")
    @classmethod
    def validate_oidc_scopes(cls, value: list[str] | None) -> list[str] | None:
        # Without `openid` the provider runs plain OAuth2: no id_token, so no
        # nonce to check and nothing that says who signed in.
        if value is not None and "openid" not in value:
            raise ValueError("OIDC scopes must include openid")
        return value

    @field_validator("publish_timezone")
    @classmethod
    def known_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError(f"Unknown time zone: {value}")
        return value

    @field_validator(
        "ranking_min_votes",
        "ranking_max_rank_spread",
        "ranking_grey_rank_spread",
        mode="before",
    )
    @classmethod
    def ranking_threshold_not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Leaderboard thresholds cannot be null")
        return value

    @field_validator(
        "dataset_voter_ids",
        "cookie_banner_enabled",
        "heading_font",
        "text_font",
        "home_banner_style",
        mode="before",
    )
    @classmethod
    def choice_not_null(cls, value: object, info: ValidationInfo) -> object:
        if value is None:
            raise ValueError(f"{info.field_name} cannot be null")
        return value

    @field_validator("matomo_url", mode="before")
    @classmethod
    def normalize_matomo_url(cls, value: object) -> str | None:
        return _normalize_matomo_url(value)

    @field_validator("matomo_site_id", mode="before")
    @classmethod
    def normalize_matomo_site_id(cls, value: object) -> str | None:
        return _normalize_matomo_site_id(value)

    @field_validator(
        "primary_color_light",
        "primary_color_dark",
        "secondary_color_light",
        "secondary_color_dark",
        mode="before",
    )
    @classmethod
    def normalize_colors(cls, value: object, info: ValidationInfo) -> str:
        if value is None:
            raise ValueError("Color cannot be null")
        color = _normalize_hex_color(value)
        if info.field_name == "primary_color_light":
            background = "#FFFFFF"
        elif info.field_name == "primary_color_dark":
            background = "#161616"
        else:
            return color
        if _contrast_ratio(color, background) < 4.5:
            raise ValueError(
                "Primary color must have a contrast ratio of at least 4.5:1 "
                "against the theme background"
            )
        return color

    @field_validator("homepage_url", mode="before")
    @classmethod
    def normalize_homepage_url(cls, value: object) -> str | None:
        return _normalize_homepage_url(value)

    @field_validator(
        "home_title", "home_prompt_placeholder", "home_banner", mode="before"
    )
    @classmethod
    def strip_home_texts(cls, value: object) -> object:
        if value is None:
            raise ValueError("Home texts cannot be null")
        # Trimmed here so that Translatable drops a text left blank rather than
        # store "".
        if isinstance(value, dict):
            return {
                locale: text.strip() if isinstance(text, str) else text
                for locale, text in value.items()
            }
        return value

    @field_validator("enabled_locales")
    @classmethod
    def validate_enabled_locales(cls, value: list[str] | None) -> list[str] | None:
        if value is None or len(value) > 0:
            return value
        raise ValueError("At least one locale must be enabled")
