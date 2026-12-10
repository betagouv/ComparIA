from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError

from utils.database.models.llms.llm import LLMDataUpsert
from utils.utils import FormJsonSchema


def payload(**overrides):
    return {
        "status": "enabled",
        "name": "Test LLM",
        "human_id": "test-llm",
        "api_model_id": "test-llm",
        "endpoint_id": uuid4(),
        "rate_limited": False,
        "lab_id": uuid4(),
        "release_date": date(2026, 1, 1),
        "license_id": uuid4(),
        "public_weights": True,
        "public_training_data": False,
        "public_training_code": False,
        "eu_hostable": True,
        "arch": "dense",
        "params": 7.0,
        "inputs": ["text"],
        "price_in": 1.0,
        "price_out": 2.0,
        **overrides,
    }


def test_fields_the_form_shows_as_optional_are_not_required_by_the_api():
    """
    The admin form only sends the fields the user touched, so a field it draws
    as optional must have a default, or creating an LLM fails with 422.
    """
    schema = LLMDataUpsert.model_json_schema(schema_generator=FormJsonSchema)
    optional = {k for k, v in schema["properties"].items() if v.get("optional")}

    assert optional
    assert optional & set(schema["required"]) == set()


def test_an_llm_can_be_created_without_the_optional_fields():
    llm = LLMDataUpsert(
        **{
            k: v
            for k, v in payload(status="disabled").items()
            if k not in ("api_model_id", "endpoint_id")
        }
    )

    assert llm.system_prompt is None
    assert llm.active_params is None
    assert llm.context_tokens is None
    assert llm.quantization is None


def test_a_moe_llm_still_needs_active_params():
    with pytest.raises(ValidationError, match="active_params"):
        LLMDataUpsert(**payload(arch="moe"))

    assert LLMDataUpsert(**payload(arch="moe", active_params=1.0)).active_params == 1.0


def test_an_enabled_llm_without_an_endpoint_is_refused():
    with pytest.raises(ValidationError, match="endpoint_id"):
        LLMDataUpsert(**payload(status="enabled", endpoint_id=None))

    with pytest.raises(ValidationError, match="api_model_id"):
        LLMDataUpsert(**payload(status="enabled", api_model_id=None))


@pytest.mark.parametrize("status", ["archived", "disabled"])
def test_an_llm_without_an_endpoint_keeps_its_status(status):
    llm = LLMDataUpsert(**payload(status=status, endpoint_id=None, api_model_id=None))

    assert llm.status == status


def test_links_are_not_required_in_the_admin_form():
    """
    An LLM card without links is fine, and the list starts empty, so the form
    should not mark the fieldset with a required asterisk.
    """
    schema = LLMDataUpsert.model_json_schema(schema_generator=FormJsonSchema)

    assert schema["properties"]["links"]["optional"] is True
    assert "links" not in schema["required"]


def test_llm_metadata_dates_are_date_only():
    llm = LLMDataUpsert(
        **payload(release_date="2026-01-02", knowledge_cutoff="2025-12-31")
    )

    assert llm.release_date == date(2026, 1, 2)
    assert llm.knowledge_cutoff == date(2025, 12, 31)
    assert llm.model_dump(mode="json")["release_date"] == "2026-01-02"

    with pytest.raises(ValidationError):
        LLMDataUpsert(**payload(release_date="2026-01-02T12:30:00"))


def test_tags_are_normalised_so_modes_can_match_them():
    llm = LLMDataUpsert(**payload(tags=[" Legal ", "legal", "Open data", ""]))
    assert llm.tags == ["legal", "open-data"]
    assert LLMDataUpsert(**payload()).tags == []


def test_a_tag_that_is_not_a_slug_is_refused():
    with pytest.raises(ValidationError, match="invalid_tag|is not a tag"):
        LLMDataUpsert(**payload(tags=["légal!"]))


def test_every_model_gets_the_arena_tools_unless_told_otherwise():
    assert LLMDataUpsert(**payload()).arena_tools is True
    assert LLMDataUpsert(**payload(arena_tools=False)).arena_tools is False
