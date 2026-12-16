from datetime import datetime
from typing import Annotated

import pytest
from fastapi.testclient import TestClient
from pydantic import Field

from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_aggregated_repository import (
    FULLTEXT_SEARCH_FIELDS,
    SEMANTIC_SEARCH_FIELDS,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_get_all_query_utils import (
    list_codelist_wildcard_properties,
)
from clinical_mdr_api.main import app
from clinical_mdr_api.models.biomedical_concepts.activity_item_class import (
    ActivityItemClass,
)
from clinical_mdr_api.models.concepts.activities.activity import ActivityListItem
from clinical_mdr_api.models.concepts.activities.activity_group import ActivityGroup
from clinical_mdr_api.models.concepts.activities.activity_instance import (
    ActivityInstanceListItem,
)
from clinical_mdr_api.models.concepts.activities.activity_sub_group import (
    ActivitySubGroup,
)
from clinical_mdr_api.models.controlled_terminologies.ct_codelist import (
    CTCodelistListItem,
    CTCodelistNameAndAttributes,
    CTCodelistTermListItem,
)
from clinical_mdr_api.models.controlled_terminologies.ct_term import CTTermListItem
from clinical_mdr_api.models.dictionaries.dictionary_term import (
    DictionaryTerm,
    DictionaryTermSubstance,
)
from clinical_mdr_api.models.table_schema import (
    FieldType,
    FilterKind,
    SearchMode,
    SearchRole,
    build_table_schema,
    resolve_search_fields,
    searchable_string_keys,
    table_field,
)
from clinical_mdr_api.models.utils import BaseModel
from common.config import settings
from common.exceptions import ValidationException


class _Child(BaseModel):
    label: Annotated[
        str, Field(json_schema_extra=table_field(search=SearchRole.OPT_IN))
    ]


class _Parent(BaseModel):
    title: Annotated[
        str,
        Field(
            json_schema_extra=table_field(
                search=SearchRole.DEFAULT, fulltext=True, semantic=True
            )
        ),
    ]
    code: Annotated[
        str,
        Field(json_schema_extra=table_field(search=SearchRole.OPT_IN, fulltext=True)),
    ] = ""
    count: Annotated[int, Field(json_schema_extra=table_field(filter=FilterKind.RANGE))]
    created: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    children: list[_Child] = Field(default_factory=list)
    child: _Child | None = None
    undeclared: str = ""


def _by_key(schema):
    return {field.key: field for field in schema.fields}


def _modes(schema):
    return {mode.mode: mode for mode in schema.search.modes}


def test_nested_models_are_flattened_and_lists_are_leaves():
    fields = _by_key(build_table_schema(_Parent))

    assert list(fields) == [
        "title",
        "code",
        "count",
        "created",
        "tags",
        "children",
        "child.label",
        "undeclared",
    ]
    assert fields["tags"].type == FieldType.LIST
    assert fields["children"].type == FieldType.LIST
    assert fields["created"].type == FieldType.DATETIME
    assert fields["count"].type == FieldType.INTEGER


def test_undeclared_fields_are_neither_searchable_nor_filterable():
    undeclared = _by_key(build_table_schema(_Parent))["undeclared"]

    assert undeclared.search == SearchRole.NONE
    assert undeclared.filter == FilterKind.NONE
    assert undeclared.fulltext is False
    assert undeclared.semantic is False


def test_free_text_filter_does_not_exist():
    assert not hasattr(FilterKind, "TEXT")


def test_a_fulltext_or_semantic_field_must_be_searchable():
    with pytest.raises(ValueError):
        table_field(fulltext=True)
    with pytest.raises(ValueError):
        table_field(search=SearchRole.NONE, semantic=True)


def test_search_fields_are_grouped_by_role():
    schema = build_table_schema(_Parent)

    assert schema.search.default_fields == ["title"]
    assert schema.search.opt_in_fields == ["code", "child.label"]


def test_modes_list_the_fields_they_can_search():
    modes = _modes(build_table_schema(_Parent))

    assert list(modes) == list(SearchMode)
    assert modes[SearchMode.CONTAINS].fields == ["title", "code", "child.label"]
    assert modes[SearchMode.WORD].fields == ["title", "code", "child.label"]
    assert modes[SearchMode.FULLTEXT].fields == ["title", "code"]
    assert modes[SearchMode.SEMANTIC].fields == ["title"]
    assert {m.mode for m in modes.values() if m.ranked} == {
        SearchMode.FULLTEXT,
        SearchMode.SEMANTIC,
    }


def test_a_mode_no_field_supports_is_left_out():
    modes = _modes(build_table_schema(_Child))

    assert set(modes) == {SearchMode.CONTAINS, SearchMode.WORD}


def test_a_mode_the_listing_does_not_implement_is_left_out():
    modes = _modes(build_table_schema(_Parent, search_modes=[SearchMode.CONTAINS]))

    assert set(modes) == {SearchMode.CONTAINS}


def test_a_disabled_mode_is_reported():
    modes = _modes(
        build_table_schema(_Parent, disabled_search_modes=[SearchMode.SEMANTIC])
    )

    assert modes[SearchMode.SEMANTIC].enabled is False
    assert modes[SearchMode.FULLTEXT].enabled is True


class TestResolveSearchFields:
    schema = build_table_schema(_Parent, disabled_search_modes=[SearchMode.SEMANTIC])

    def test_default_fields_are_searched_when_none_is_requested(self):
        assert resolve_search_fields(self.schema, SearchMode.CONTAINS, None) == [
            "title"
        ]

    def test_the_default_fields_are_the_same_in_every_mode_that_supports_them(self):
        assert resolve_search_fields(self.schema, SearchMode.FULLTEXT, None) == [
            "title"
        ]

    def test_any_combination_of_the_fields_of_the_mode_can_be_requested(self):
        assert resolve_search_fields(self.schema, SearchMode.FULLTEXT, "code") == [
            "code"
        ]
        assert resolve_search_fields(
            self.schema, SearchMode.FULLTEXT, "code,title"
        ) == ["code", "title"]

    def test_requested_fields_are_returned_once_in_order(self):
        assert resolve_search_fields(
            self.schema, SearchMode.CONTAINS, "child.label, title,child.label"
        ) == ["child.label", "title"]

    def test_a_field_the_mode_cannot_search(self):
        with pytest.raises(ValidationException, match=r"child\.label") as error:
            resolve_search_fields(self.schema, SearchMode.FULLTEXT, "title,child.label")
        assert "fields that can be searched: title" in error.value.msg

    def test_a_field_that_does_not_exist(self):
        with pytest.raises(ValidationException, match="nope"):
            resolve_search_fields(self.schema, SearchMode.CONTAINS, "nope")

    def test_a_disabled_mode(self):
        with pytest.raises(ValidationException, match="disabled"):
            resolve_search_fields(self.schema, SearchMode.SEMANTIC, None)

    def test_a_mode_the_listing_does_not_have(self):
        schema = build_table_schema(_Child)
        with pytest.raises(ValidationException, match="not supported"):
            resolve_search_fields(schema, SearchMode.SEMANTIC, None)

    def test_a_mode_without_default_field_asks_for_fields(self):
        schema = build_table_schema(_Child)
        with pytest.raises(ValidationException, match="search_fields"):
            resolve_search_fields(schema, SearchMode.CONTAINS, None)


class TestCodelistSchema:
    schema = build_table_schema(CTCodelistListItem)
    fields = _by_key(schema)
    modes = _modes(schema)

    def test_search_fields(self):
        assert self.schema.search.default_fields == [
            "name.name",
            "attributes.nci_preferred_name",
        ]
        assert set(self.schema.search.opt_in_fields) == {
            "codelist_uid",
            "attributes.name",
            "attributes.submission_value",
            "attributes.definition",
        }

    def test_modes(self):
        # Not the codelist name: the sponsor preferred name, submission value and NCI name
        assert self.modes[SearchMode.FULLTEXT].fields == [
            "name.name",
            "attributes.submission_value",
            "attributes.nci_preferred_name",
        ]
        assert self.modes[SearchMode.SEMANTIC].fields == ["name.name"]
        assert set(self.modes[SearchMode.CONTAINS].fields) == {
            *self.schema.search.default_fields,
            *self.schema.search.opt_in_fields,
        }

    def test_the_submission_value_is_opt_in_in_every_mode_that_supports_it(self):
        assert self.fields["attributes.submission_value"].search == SearchRole.OPT_IN
        assert "attributes.submission_value" in self.modes[SearchMode.CONTAINS].fields
        assert "attributes.submission_value" in self.modes[SearchMode.FULLTEXT].fields
        assert (
            "attributes.submission_value" not in self.modes[SearchMode.SEMANTIC].fields
        )

    def test_filters(self):
        # Few concrete values: a filter. Free text: searchable, not a filter.
        assert self.fields["library_name"].filter == FilterKind.FACET
        assert self.fields["attributes.nci_preferred_name"].search == SearchRole.DEFAULT
        assert self.fields["attributes.nci_preferred_name"].filter == FilterKind.NONE
        assert self.fields["name.start_date"].filter == FilterKind.RANGE
        assert self.fields["attributes.extensible"].type == FieldType.BOOLEAN
        assert self.fields["catalogue_names"].type == FieldType.LIST

    def test_score_is_not_searchable(self):
        assert self.fields["score"].search == SearchRole.NONE
        assert self.schema.search.score_field == "score"
        assert "score" not in CTCodelistNameAndAttributes.model_fields

    def test_searchable_fields_are_declared_for_the_wildcard(self):
        wildcard = set(list_codelist_wildcard_properties())

        assert wildcard == {
            "codelist_uid",
            "value_node_name.name",
            "value_node_attributes.name",
            "value_node_attributes.submission_value",
            "value_node_attributes.preferred_term",
            "value_node_attributes.definition",
        }
        assert len(wildcard) == len(searchable_string_keys(CTCodelistListItem))

    def test_fields_flagged_for_a_mode_are_implemented_by_the_repository(self):
        # The flags say what a field can do, the repository how: they must not drift apart
        assert {key for key, field in self.fields.items() if field.fulltext} == set(
            FULLTEXT_SEARCH_FIELDS
        )
        assert {key for key, field in self.fields.items() if field.semantic} == set(
            SEMANTIC_SEARCH_FIELDS
        )


def test_declarations_are_not_leaked_to_the_openapi_schema():
    properties = CTCodelistNameAndAttributes.model_json_schema()["properties"]
    assert "table_schema" not in properties["codelist_uid"]


def test_endpoint_describes_the_codelists_listing():
    with TestClient(app) as client:
        response = client.get("/ct/codelists/table-schema")

    assert response.status_code == 200
    body = response.json()
    assert body["search"]["default_fields"] == [
        "name.name",
        "attributes.nci_preferred_name",
    ]
    assert body["search"]["score_field"] == "score"
    modes = {mode["mode"]: mode for mode in body["search"]["modes"]}
    assert set(modes) == {"contains", "word", "fulltext", "semantic"}
    assert modes["semantic"] == {
        "mode": "semantic",
        "enabled": settings.embedding_enabled,
        "ranked": True,
        "fields": ["name.name"],
    }
    assert modes["fulltext"]["fields"] == [
        "name.name",
        "attributes.submission_value",
        "attributes.nci_preferred_name",
    ]
    assert modes["contains"]["ranked"] is False


class TestTermListingSchemas:
    terms = build_table_schema(CTTermListItem)
    codelist_terms = build_table_schema(CTCodelistTermListItem)

    def test_terms_listing(self):
        assert self.terms.search.default_fields == [
            "name.sponsor_preferred_name",
            "attributes.nci_preferred_name",
            "attributes.synonyms",
        ]
        assert self.terms.search.opt_in_fields == [
            "attributes.concept_id",
            "attributes.definition",
        ]
        fields = _by_key(self.terms)
        assert fields["attributes.synonyms"].type == FieldType.LIST
        assert fields["attributes.synonyms"].fulltext is True
        assert fields["attributes.synonyms"].semantic is False
        assert fields["library_name"].filter == FilterKind.FACET
        assert fields["name.status"].filter == FilterKind.FACET
        assert fields["attributes.start_date"].filter == FilterKind.RANGE
        # The codelists of a term are a list of models: a leaf, with no way to search it
        assert fields["codelists"].type == FieldType.LIST
        assert fields["codelists"].search == SearchRole.NONE
        assert fields["score"].search == SearchRole.NONE

    def test_synonyms_are_searched_by_default_in_every_mode_but_semantic(self):
        modes = _modes(self.terms)
        synonyms = "attributes.synonyms"
        assert synonyms in modes[SearchMode.CONTAINS].fields
        assert synonyms in modes[SearchMode.WORD].fields
        assert synonyms in modes[SearchMode.FULLTEXT].fields
        assert synonyms not in modes[SearchMode.SEMANTIC].fields

    def test_listing_of_the_terms_of_a_codelist(self):
        assert self.codelist_terms.search.default_fields == ["sponsor_preferred_name"]
        assert self.codelist_terms.search.opt_in_fields == [
            "concept_id",
            "nci_preferred_name",
            "definition",
            "submission_value",
        ]
        fields = _by_key(self.codelist_terms)
        assert fields["submission_value"].fulltext is True
        assert fields["submission_value"].semantic is False
        assert fields["name_status"].filter == FilterKind.FACET
        assert fields["start_date"].filter == FilterKind.RANGE
        # Still filters of the table, as before the search
        assert fields["order"].filter == FilterKind.FACET
        assert fields["ordinal"].filter == FilterKind.FACET

    @pytest.mark.parametrize("schema", [terms, codelist_terms])
    def test_only_the_name_is_semantic(self, schema):
        semantic = _modes(schema)[SearchMode.SEMANTIC]
        assert len(semantic.fields) == 1
        assert semantic.fields[0].endswith("sponsor_preferred_name")

    def test_the_codelist_name_of_the_codelist_is_not_a_term_field(self):
        # The terms are searched for themselves: the fields of the codelist are for the listing of codelists
        assert not any(
            "codelist_name" in field.key and field.search != SearchRole.NONE
            for field in self.terms.fields
        )


class TestDictionaryListingSchemas:
    terms = build_table_schema(
        DictionaryTerm, search_modes=(SearchMode.CONTAINS, SearchMode.WORD)
    )
    substances = build_table_schema(
        DictionaryTermSubstance, search_modes=(SearchMode.CONTAINS, SearchMode.WORD)
    )

    @pytest.mark.parametrize("schema", [terms, substances])
    def test_only_contains_and_word_are_offered(self, schema):
        assert {mode.mode for mode in schema.search.modes} == {
            SearchMode.CONTAINS,
            SearchMode.WORD,
        }

    @pytest.mark.parametrize("schema", [terms, substances])
    def test_search_fields(self, schema):
        assert schema.search.default_fields == ["name"]
        assert set(schema.search.opt_in_fields) == {
            "dictionary_id",
            "abbreviation",
            "definition",
        }

    def test_filters(self):
        fields = _by_key(self.terms)
        assert fields["library_name"].filter == FilterKind.FACET
        assert fields["status"].filter == FilterKind.FACET
        assert fields["start_date"].filter == FilterKind.RANGE
        assert fields["name_sentence_case"].search == SearchRole.NONE

    def test_pclass_is_not_searchable(self):
        # The nested model of a substance's drug class is flattened, and none of its fields are flagged
        fields = _by_key(self.substances)
        pclass_fields = [key for key in fields if key.startswith("pclass.")]
        assert pclass_fields
        assert all(fields[key].search == SearchRole.NONE for key in pclass_fields)


class TestActivityListingSchemas:
    activities = build_table_schema(ActivityListItem)
    instances = build_table_schema(ActivityInstanceListItem)
    groups = build_table_schema(ActivityGroup)
    subgroups = build_table_schema(ActivitySubGroup)
    item_classes = build_table_schema(ActivityItemClass)

    @pytest.mark.parametrize(
        "schema", [activities, instances, groups, subgroups, item_classes]
    )
    def test_the_name_is_searched_by_default(self, schema):
        assert schema.search.default_fields == ["name"]

    def test_fulltext_is_on_the_name_of_activities_and_instances_only(self):
        for schema in (self.activities, self.instances):
            assert _modes(schema)[SearchMode.FULLTEXT].fields == ["name"]
        for schema in (self.groups, self.subgroups, self.item_classes):
            assert SearchMode.FULLTEXT not in _modes(schema)

    @pytest.mark.parametrize(
        "schema", [activities, instances, groups, subgroups, item_classes]
    )
    def test_there_is_no_semantic_search(self, schema):
        assert SearchMode.SEMANTIC not in _modes(schema)

    def test_the_parents_of_an_instance_are_facet_filters_not_searches(self):
        fields = _by_key(self.instances)
        for key in ("activity_name", "activity_instance_class.name"):
            assert fields[key].filter == FilterKind.FACET
            assert fields[key].search == SearchRole.NONE
        # Nor are the parents of an activity: its groupings are a list, a leaf with no way to search it
        assert _by_key(self.activities)["activity_groupings"].search == SearchRole.NONE
        assert not any("group" in key for key in self.activities.search.opt_in_fields)
        assert not any("group" in key for key in self.instances.search.opt_in_fields)

    def test_free_text_fields_are_opt_in_searches_not_filters(self):
        fields = _by_key(self.instances)
        for key in ("definition", "topic_code", "adam_param_code", "nci_concept_id"):
            assert fields[key].search == SearchRole.OPT_IN
            assert fields[key].filter == FilterKind.NONE

    def test_booleans_are_facet_filters(self):
        fields = _by_key(self.instances)
        for key in ("is_research_lab", "is_data_sharing", "is_legacy_usage"):
            assert fields[key].type == FieldType.BOOLEAN
            assert fields[key].filter == FilterKind.FACET
        assert _by_key(self.activities)["is_data_collected"].filter == FilterKind.FACET

    @pytest.mark.parametrize(
        "schema", [activities, instances, groups, subgroups, item_classes]
    )
    def test_library_and_status_are_facets_and_the_date_a_range(self, schema):
        fields = _by_key(schema)
        assert fields["library_name"].filter == FilterKind.FACET
        assert fields["status"].filter == FilterKind.FACET
        assert fields["start_date"].filter == FilterKind.RANGE
