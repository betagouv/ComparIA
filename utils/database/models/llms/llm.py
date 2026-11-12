import re
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from pydantic import AfterValidator, model_validator
from pydantic.networks import HttpUrl
from pydantic_core import PydanticCustomError
from sqlalchemy import Date, true
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, Relationship, SQLModel, String

from utils.validation import NonEmptyStr, StripAndEmptyAsNone

from ..utils import BaseDBModel
from .constants import LLMArchKind, LLMInput, LLMStatus
from .endpoint import LLMEndpoint
from .lab import LLMLab
from .license import LLMLicense

FIELDS = {
    "lab_id": {
        "title": "Lab",
        "description": "The lab that developed the LLM, create it first if not already available",
    },
    "license_id": {
        "title": "License",
        "description": "The LLM's license, create it first if not already available",
    },
    "endpoint_id": {
        "title": "Endpoint",
        "description": "The LLM's endpoint information, create it first if not already available",
    },
    "human_id": {
        "title": "Readable id",
        "description": "(legacy id), usually the LLM id specified in 'api_model_id'",
    },
    "api_model_id": {
        "title": "API model id",
        "description": "Complete identifier used for API calls.",
    },
    "status": {
        "description": "enabled: callable and displayed in llm list + rankings; archived: not callable but displayed in llm list + rankings; disabled: not callable and hidden in llm list + rankings.",
    },
    "name": {
        "title": "Readable name",
    },
    "rate_limited": {
        "description": "Apply rate limits (usually for high API costs LLMs).",
    },
    "custom_selectable": {
        "title": "Selectable in custom mode",
        "description": "Whether visitors can pick this LLM themselves in custom mode. When off, it shows greyed out there and only comes up in random draws.",
    },
    "arena_tools": {
        "title": "Gets the arena's tools",
        "description": "Turn off for a system that brings its own retrieval or tools behind its endpoint. It is then always called without tools, even when the comparison has some, while the model it faces keeps them.",
    },
    "release_date": {},
    "knowledge_cutoff": {
        "description": "Date after which the LLM no longer has knowledge.",
    },
    "arch": {
        "description": "LLM architecture, Use `maybe-*` if information is not confirmed.",
    },
    "params": {
        "description": "Total parameters in billions.",
    },
    "active_params": {
        "description": "Active parameters in billions (only for MoE LLMs).",
    },
    "context_tokens": {
        "description": "Size of its context window in tokens.",
    },
    "quantization": {
        "description": "Quantization scheme applied (q4, q8, or None for full precision).",
    },
    "inputs": {
        "title": "Modalities",
        "description": "What kind of media the LLM can have in input.",
    },
    "public_weights": {
        "description": "Whether the LLM weights are public.",
    },
    "public_training_data": {
        "description": "Whether the LLM training data is public.",
    },
    "public_training_code": {
        "description": "Whether the LLM training code is public.",
    },
    "eu_hostable": {
        "description": "Whether the LLM is hostable in the EU.",
    },
    "price_in": {
        "description": "Price per million input tokens in USD.",
    },
    "price_out": {
        "description": "Price per million output tokens in USD.",
    },
    "system_prompt": {
        "description": "System message to add in llm call if specified",
    },
    "links": {
        "description": "List of links to display in LLM card.",
    },
    "tags": {
        "description": "Free labels such as 'legal' or 'sovereign'. Selection modes can draw only the models carrying some of them.",
    },
}

_TAG = re.compile(r"^[a-z0-9][a-z0-9_-]{0,49}$")


def normalize_tags(tags: list[str]) -> list[str]:
    """
    Lowercase, trim and deduplicate, so that 'Legal ' and 'legal' are one tag:
    selection modes compare tags as plain strings.
    """
    normalized: list[str] = []
    for tag in tags:
        value = re.sub(r"\s+", "-", tag.strip().lower())
        if not value:
            continue
        if not _TAG.match(value):
            raise PydanticCustomError(
                "invalid_tag",
                "'{tag}' is not a tag: use letters, digits, '-' or '_'.",
                {"tag": tag},
            )
        if value not in normalized:
            normalized.append(value)
    return normalized


Tags = Annotated[list[str], AfterValidator(normalize_tags)]


class Link(SQLModel):
    text: NonEmptyStr
    url: HttpUrl


class LLMDataBase(BaseDBModel):
    status: Annotated[LLMStatus, Field(sa_type=String, **FIELDS["status"])]
    name: Annotated[NonEmptyStr, Field(**FIELDS["name"])]
    human_id: Annotated[
        NonEmptyStr, Field(index=True, unique=True, **FIELDS["human_id"])
    ]
    api_model_id: Annotated[
        str | None, StripAndEmptyAsNone, Field(default=None, **FIELDS["api_model_id"])
    ]  # used to computed litellm args alongside LLMEndpoint data
    endpoint_id: Annotated[
        UUID | None,
        Field(default=None, foreign_key="llm_endpoint.id", **FIELDS["endpoint_id"]),
    ]
    rate_limited: Annotated[bool, Field(**FIELDS["rate_limited"])]  # previous "pricey"
    custom_selectable: Annotated[
        bool,
        Field(
            default=True,
            sa_column_kwargs={"server_default": true()},
            **FIELDS["custom_selectable"],
        ),
    ]
    arena_tools: Annotated[
        bool,
        Field(
            default=True,
            sa_column_kwargs={"server_default": true()},
            **FIELDS["arena_tools"],
        ),
    ]
    lab_id: Annotated[UUID, Field(foreign_key="llm_lab.id", **FIELDS["lab_id"])]
    release_date: Annotated[date, Field(sa_type=Date, **FIELDS["release_date"])]
    knowledge_cutoff: Annotated[
        date | None, Field(default=None, sa_type=Date, **FIELDS["knowledge_cutoff"])
    ]
    license_id: Annotated[
        UUID, Field(foreign_key="llm_license.id", **FIELDS["license_id"])
    ]
    public_weights: Annotated[bool, Field(**FIELDS["public_weights"])]
    public_training_data: Annotated[bool, Field(**FIELDS["public_training_data"])]
    public_training_code: Annotated[bool, Field(**FIELDS["public_training_code"])]
    eu_hostable: Annotated[bool, Field(**FIELDS["eu_hostable"])]
    arch: Annotated[LLMArchKind, Field(sa_type=String, **FIELDS["arch"])]
    params: Annotated[float, Field(**FIELDS["params"])]
    active_params: Annotated[
        float | None, Field(default=None, **FIELDS["active_params"])
    ]
    context_tokens: Annotated[
        int | None, Field(default=None, **FIELDS["context_tokens"])
    ]
    quantization: Annotated[
        Literal["q4", "q8"] | None,
        Field(default=None, sa_type=String, **FIELDS["quantization"]),
    ]
    inputs: Annotated[
        list[LLMInput],
        Field(sa_type=JSONB, **FIELDS["inputs"]),
    ]
    price_in: Annotated[float, Field(**FIELDS["price_in"])]
    price_out: Annotated[float, Field(**FIELDS["price_out"])]
    system_prompt: Annotated[
        NonEmptyStr | None, Field(default=None, **FIELDS["system_prompt"])
    ]
    links: Annotated[
        list[Link],
        Field(
            sa_type=JSONB,
            schema_extra={"json_schema_extra": {"optional": True}},
            **FIELDS["links"],
        ),
        AfterValidator(jsonable_encoder),
    ] = []
    tags: Annotated[
        Tags,
        Field(
            sa_type=JSONB,
            sa_column_kwargs={"server_default": "[]"},
            schema_extra={"json_schema_extra": {"optional": True}},
            **FIELDS["tags"],
        ),
    ] = []


class LLMData(LLMDataBase, table=True):
    """
    LLM definition.

    Contains basic LLM information and links to licence, lab and endpoint.
    """

    __tablename__ = "llm_data"

    lab: LLMLab = Relationship(
        sa_relationship_kwargs={"foreign_keys": "[LLMData.lab_id]", "lazy": "joined"}
    )
    license: LLMLicense = Relationship(
        sa_relationship_kwargs={
            "foreign_keys": "[LLMData.license_id]",
            "lazy": "joined",
        }
    )
    endpoint: LLMEndpoint | None = Relationship(
        sa_relationship_kwargs={
            "foreign_keys": "[LLMData.endpoint_id]",
            "lazy": "joined",
        }
    )


class LLMDataUpsert(LLMDataBase):
    @model_validator(mode="after")
    def check_active_params_is_defined_if_moe(self):
        """
        Assert active_params is defined if arch == "moe".

        Checked on the model and not the field: active_params defaults to None,
        and field validators do not run on a field the payload leaves out.
        """
        if "moe" in self.arch and self.active_params is None:
            raise PydanticCustomError(
                "missing_active_params",
                f"LLM's arch is '{self.arch}' and requires 'active_params' to be defined.",
            )

        return self

    @model_validator(mode="after")
    def check_endpoint(self):
        """
        Refuse an enabled LLM with no endpoint or no API model ID.

        It cannot be called, so it used to be saved as disabled instead, and
        an admin who enabled it found it hidden everywhere without being told.
        """
        if self.status == "enabled" and (not self.endpoint_id or not self.api_model_id):
            missing = [
                name
                for name, value in (
                    ("endpoint_id", self.endpoint_id),
                    ("api_model_id", self.api_model_id),
                )
                if not value
            ]
            raise PydanticCustomError(
                "missing_endpoint",
                "An enabled LLM needs an endpoint and an API model ID (missing: "
                "{missing}). Fill them in, or set the status to archived or "
                "disabled.",
                {"missing": ", ".join(missing)},
            )
        return self


class LLMDataPublic(LLMDataBase):
    # add license + lab?
    pass
