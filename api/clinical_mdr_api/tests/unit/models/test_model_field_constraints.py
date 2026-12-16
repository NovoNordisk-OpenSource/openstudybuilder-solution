"""Unit tests for response/request field constraints that keep the API's
documented OpenAPI types honest."""

import json
from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from clinical_mdr_api.models.complexity_score import BurdenInput
from clinical_mdr_api.models.concepts.concept import NumericValuePostInput
from clinical_mdr_api.models.concepts.unit_definitions.unit_definition import (
    UnitDefinitionPatchInput,
    UnitDefinitionPostInput,
)
from clinical_mdr_api.models.controlled_terminologies.ct_package import CTPackage
from clinical_mdr_api.models.controlled_terminologies.ct_term import (
    CTTermCodelistInput,
    CTTermNewCodelist,
)
from clinical_mdr_api.models.odms.item_group import OdmItemGroupPostInput
from clinical_mdr_api.models.standard_data_models.sponsor_model_schema import (
    SponsorModelSchemaCreateInput,
)
from clinical_mdr_api.models.syntax_templates.template_parameter_multi_select_input import (
    TemplateParameterMultiSelectInput,
)
from common.config import settings


def _package(import_date: datetime) -> CTPackage:
    return CTPackage(
        uid="CTPackage_000001",
        catalogue_name="SDTM CT",
        name="SDTM CT 2020-03-27",
        description=None,
        registration_status=None,
        extends_package=None,
        import_date=import_date,
        effective_date=date(2020, 3, 27),
    )


class TestCTPackageImportDate:
    def test_naive_value_is_stamped_utc(self):
        # `import_date` is documented as `format: date-time`, which requires an
        # offset. Packages imported before import dates were stored with a
        # timezone hold a naive value in the database.
        package = _package(datetime(2020, 3, 27, 12, 30))
        assert package.import_date.tzinfo is not None
        assert package.import_date.utcoffset().total_seconds() == 0

    def test_aware_value_is_left_alone(self):
        aware = datetime(2020, 3, 27, 12, 30, tzinfo=UTC)
        assert _package(aware).import_date == aware


class TestSponsorModelSchemaVersion:
    def test_accepts_largest_value_neo4j_can_store(self):
        model = SponsorModelSchemaCreateInput(
            schema_version=settings.max_int_neo4j, schema="a: 1"
        )
        assert model.schema_version == settings.max_int_neo4j

    def test_rejects_value_wider_than_64_bits(self):
        # Larger values used to reach the database and crash the write with a 500.
        with pytest.raises(ValidationError, match="less_than_equal"):
            SponsorModelSchemaCreateInput(
                schema_version=settings.max_int_neo4j + 1, schema="a: 1"
            )


# Numeric fields documented as `type: number`. Lax validation used to coerce
# `false` to 0.0 and "1.5" to 1.5, so schema-violating input was accepted.
NOT_A_NUMBER = [False, True, "1.5"]


BURDEN = {
    "burden_id": "B1",
    "name": "Name",
    "description": "Description",
    "site_burden": 1,
    "patient_burden": 2.5,
    "median_cost_usd": 10,
}


class TestBurdenInputNumbers:
    def test_accepts_int_and_float(self):
        burden = BurdenInput.model_validate_json(json.dumps(BURDEN))
        assert burden.site_burden == 1.0
        assert burden.patient_burden == 2.5
        assert burden.median_cost_usd == 10.0

    @pytest.mark.parametrize(
        "field", ["site_burden", "patient_burden", "median_cost_usd"]
    )
    @pytest.mark.parametrize("value", NOT_A_NUMBER)
    def test_rejects_non_numbers(self, field, value):
        payload = json.dumps(BURDEN | {field: value})
        with pytest.raises(ValidationError):
            BurdenInput.model_validate_json(payload)


class TestTemplateParameterValue:
    @pytest.mark.parametrize("value", [None, 0, 1.5])
    def test_accepts_numbers_and_null(self, value):
        assert TemplateParameterMultiSelectInput(value=value).value == value

    @pytest.mark.parametrize("value", NOT_A_NUMBER)
    def test_rejects_non_numbers(self, value):
        with pytest.raises(ValidationError):
            TemplateParameterMultiSelectInput(value=value)


@pytest.mark.parametrize(
    "model, field, value",
    [
        (CTTermCodelistInput, "order", False),
        (CTTermCodelistInput, "order", "1"),
        (CTTermNewCodelist, "order", False),
        (UnitDefinitionPostInput, "order", False),
        (UnitDefinitionPatchInput, "order", True),
        (NumericValuePostInput, "value", False),
        (NumericValuePostInput, "value", "1.5"),
        (OdmItemGroupPostInput, "repeating", None),
    ],
)
def test_input_field_rejects_wrong_type(model, field, value):
    # Lax validation coerced these (false to 0, "1" to 1, null to "false"),
    # so schema-violating input was accepted (schemathesis ST201).
    payload = json.dumps({field: value})
    with pytest.raises(ValidationError) as exc_info:
        model.model_validate_json(payload)

    field_errors = [e for e in exc_info.value.errors() if e["loc"][:1] == (field,)]
    assert field_errors, f"{model.__name__}.{field} accepted {value!r}"
    assert all(e["type"] != "missing" for e in field_errors)
