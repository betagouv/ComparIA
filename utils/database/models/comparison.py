import uuid
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ValidationInfo, computed_field, model_validator
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, Relationship, SQLModel, String

from backend.arena.reveal import RevealData, get_reveal_data
from backend.config import CustomModelsSelection
from utils.validation import StripAndEmptyAsNone

from .turn import Turn, TurnPublic, TurnRead
from .utils import BaseDBModel, BotPos, OptionalDatetime

ArchivedReason = Literal[
    # FIXME remove commented archived reasons (should not happen anymore)
    "corrupted_no_model",
    "corrupted_against_self",  # some Comparison llm_id_(a|b) are equal
    "corrupted_no_response",  # Comparison has no LLMMessage at all
    "corrupted_response_all_none",  # some Comparison Turns side has all its LLMMessage.content as None
    "corrupted_response_last_none",  # some Comparison Turn side has its last LLMMessage.content as None
    "corrupted_response_some_none",  # some Comparison Turn side has at least one LLMMessage.content as None
    "corrupted_response_all_empty",  # some Comparison Turn side has all its LLMMessage.content as ''
    "corrupted_response_last_empty",  # some Comparison Turn side has its last LLMMessage.content as ''
    "corrupted_response_some_empty",  # some Comparison Turn side has at least one LLMMessage.content as ''
    "corrupted_model_stream",  # some Comparison Turn side has at least one LLMMessage.content with ModelResponse or ModelResponseStream in it
    "corrupted_not_equal_length",
    # "corrupted_out_of_range_reactions",
    # "corrupted_to_model_msg_reactions",
    # "corrupted_no_choice_votes",
    # "duplicate",
    # "duplicate_has_vote",
    "spam",
    "pii",
    "unknown_llm",
    "blacklist_grok",
    "unknown",
]
# TODO could be fixed?
# - "corrupted_response_(last|some)_(none|empty)":
#   - remove corresponding UserMessage + LLMMessage
# - "corrupted_model_stream": reparse LLMMessage content

LLMDataId = Annotated[uuid.UUID, Field(foreign_key="llm_data.id")]
# Marker for comparisons created before the accepted terms were recorded.
LEGACY_PARTICIPATION_TERMS_VERSION = "legacy-pre-versioning"


# What the browser and the dataset are allowed to learn about a failure. The
# provider's own message names the endpoint, the provider and often the model
# itself, which would undo the blind arena, so it stays in the log and only one
# of these codes travels.
ErrorCode = Literal["timeout", "context_too_long", "empty_response", "provider_error"]


class ErrorDetails(BaseModel):
    # Optional, because rows written before the codes existed hold the raw
    # provider text in `message` and still have to load. New rows put the code
    # in both fields: clients read `message`.
    code: ErrorCode | None = None
    message: str
    # turn_index: int
    pos: BotPos | None = None
    is_timeout: bool = False


class ComparisonBase(BaseDBModel):
    ip: str  # WARNING: PII
    visitor_id: str | None = None
    user_id: Annotated[uuid.UUID | None, Field(foreign_key="auth_user.id")] = None
    anonymous_user_hash: str | None = None
    participation_terms_version: str = LEGACY_PARTICIPATION_TERMS_VERSION
    cohorts: Annotated[str | None, StripAndEmptyAsNone] = None
    # The key of the selection mode it was drawn under. Not a foreign key: a
    # deleted mode leaves its comparisons, and the dataset, with its key.
    mode: Annotated[str, Field(sa_type=String)]
    custom_models_selection: Annotated[CustomModelsSelection, Field(sa_type=JSONB)] = (
        None
    )
    # Tool keys the visitor selected, fixed for the whole comparison so that
    # every turn ran under the same conditions.
    enabled_tools: Annotated[list[str], Field(sa_type=JSONB)] = []
    revealed: bool = False
    revealed_at: OptionalDatetime = None

    # a
    llm_id_a: LLMDataId
    system_msg_a: str | None = None

    # b
    llm_id_b: LLMDataId
    system_msg_b: str | None = None

    error: Annotated[ErrorDetails | None, Field(sa_type=JSONB)] = None


class ComparisonWithAnalyzeData(ComparisonBase):
    # LLM analyze metadata
    llm_analyzed: bool | None = None
    contains_pii: bool | None = None
    contains_spam: bool | None = None
    short_summary: str | None = None
    keywords: Annotated[list[str] | None, Field(sa_type=JSONB)] = None
    categories: Annotated[list[str] | None, Field(sa_type=JSONB)] = None
    languages: Annotated[list[str] | None, Field(sa_type=JSONB)] = None
    # Every score the decision model gave and the model id, so a threshold can
    # move later without asking the model again. None before the decision model,
    # stored as SQL NULL: the JSON value null would pass 'IS NOT NULL'.
    analysis_scores: Annotated[dict | None, Field(sa_type=JSONB(none_as_null=True))] = (
        None
    )

    # archived metadata
    archived: bool | None = None
    archived_reason: Annotated[ArchivedReason | None, Field(sa_type=String)] = None
    archived_at: OptionalDatetime = None

    # Learnt by trying (backend/tools/services.py), not decided in advance: null
    # when no tool was offered to that side this conversation, so "not
    # applicable" and "declined" stay distinguishable when ranking is filtered.
    tool_capable_a: bool | None = None
    tool_capable_b: bool | None = None

    # Set aside for a partner's evaluation: kept out of the open dataset and
    # sent to the destinations receiving the reserved one. The date tells
    # whether a reserved run has already sent it. See utils/dataset/reservation.py.
    reserved_at: OptionalDatetime = None
    # Kept when it is unreserved: a partner who received it keeps it, and
    # reserving it again must still say so.
    first_reserved_at: OptionalDatetime = None


class Comparison(ComparisonWithAnalyzeData, table=True):
    turns: list[Turn] = Relationship(
        back_populates="comparison",
        cascade_delete=True,
        sa_relationship_kwargs={"lazy": "selectin", "order_by": "Turn.created_at"},
    )


class ComparisonCreate(ComparisonBase):
    pass


class ComparisonRead(ComparisonBase):
    turns: list[TurnRead]


class ComparisonPublic(SQLModel):
    id: uuid.UUID
    mode: str
    custom_models_selection: CustomModelsSelection
    enabled_tools: list[str]
    error: ErrorDetails | None
    turns: list[TurnPublic]
    revealed: bool
    reveal_data: RevealData | None = None

    # Used to build reveal_data, FIXME maybe compute reveal_data outside and pass it in ctx
    llm_id_a: uuid.UUID | None
    llm_id_b: uuid.UUID | None
    system_msg_a: str | None = None
    system_msg_b: str | None = None

    @model_validator(mode="after")
    def inject_reveal_data(self, info: ValidationInfo) -> Self:
        if self.revealed:
            if self.reveal_data is None and info.context is not None:
                llms = info.context.get("llms_data")
                # A model disabled since the comparison has left the catalogue,
                # so its impact cannot be computed. The conversation itself
                # stays readable rather than taking the whole list down.
                if (
                    llms is not None
                    and self.llm_id_a in llms.all
                    and self.llm_id_b in llms.all
                ):
                    self.reveal_data = get_reveal_data(self, llms)
        else:
            self.llm_id_a = None
            self.llm_id_b = None
            # A system prompt is often written for one model and names it, so
            # withholding the ids while sending these through would hand the
            # answer to anyone reading the response.
            self.system_msg_a = None
            self.system_msg_b = None

        return self


class ComparisonArchiveUpdate(SQLModel):
    archived: Literal[True] = True
    archived_reason: ArchivedReason
    archived_at: datetime


class ComparisonUnarchiveUpdate(SQLModel):
    archived: Literal[None, False] = None
    archived_reason: Literal[None] = None
    archived_at: Literal[None] = None


class ComparisonLLMAnalysisUpdate(SQLModel):
    """
    Model to validate LLM analysis and update Comparison
    """

    llm_analyzed: Literal[True] = True
    contains_pii: bool
    contains_spam: bool
    # short_summary and keywords are no longer written: old rows keep theirs.
    categories: list[str]
    languages: list[str]
    analysis_scores: dict

    @computed_field  # type: ignore[prop-decorator]
    @property
    def archived(self) -> bool:
        return self.contains_pii or self.contains_spam

    @computed_field  # type: ignore[prop-decorator]
    @property
    def archived_reason(self) -> Literal["spam", "pii"] | None:
        if self.contains_spam:
            return "spam"
        if self.contains_pii:
            return "pii"
        return None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def archived_at(self) -> datetime | None:
        return datetime.now() if self.archived else None


class ComparisonLLMAnalysisFailedUpdate(SQLModel):
    """
    Model to update Comparison when LLM analysis fails.
    """

    llm_analyzed: Literal[False] = False
    # FIXME archive it directly?
    # archived: Literal[True] = True
    # archived_reason: Literal["failed_analysis"] = "failed_analysis"
    # archived_at: AutoDatetime
