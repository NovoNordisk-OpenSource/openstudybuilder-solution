from abc import ABC
from typing import Any

from neomodel import db
from pydantic import BaseModel

from clinical_mdr_api.domain_repositories.dictionaries.dictionary_term_repository import (
    DictionaryTermGenericRepository,
)
from clinical_mdr_api.domains.dictionaries.dictionary_term import (
    DictionaryTermAR,
    DictionaryTermVO,
)
from clinical_mdr_api.domains.versioned_object_aggregate import LibraryVO
from clinical_mdr_api.models.dictionaries.dictionary_term import (
    DictionaryTerm,
    DictionaryTermVersion,
)
from clinical_mdr_api.models.table_schema import (
    SearchMode,
    TableSchema,
    build_table_schema,
    resolve_search_fields,
)
from clinical_mdr_api.models.utils import GenericFilteringReturn
from clinical_mdr_api.repositories._utils import FilterOperator
from clinical_mdr_api.services._meta_repository import MetaRepository
from clinical_mdr_api.services._utils import (
    calculate_diffs,
    fill_missing_values_in_base_model_from_reference_base_model,
    is_library_editable,
)
from clinical_mdr_api.utils import is_attribute_in_model, normalize_string
from common.auth.user import user
from common.exceptions import (
    BusinessLogicException,
    NotFoundException,
    ValidationException,
)


class DictionaryTermGenericService(ABC):
    @classmethod
    def get_input_or_previous_property(
        cls, input_property: Any, previous_property: Any
    ):
        return input_property if input_property is not None else previous_property

    aggregate_class = DictionaryTermAR
    version_class = DictionaryTermVersion
    repository_interface = DictionaryTermGenericRepository
    _repos: MetaRepository
    author_id: str

    def __init__(self):
        self.author_id = user().id()
        self._repos = MetaRepository(self.author_id)

    def __del__(self):
        self._repos.close()

    @property
    def repository(self) -> DictionaryTermGenericRepository:
        assert self._repos is not None
        return self.repository_interface()

    def _transform_aggregate_root_to_pydantic_model(
        self, item_ar: DictionaryTermAR
    ) -> DictionaryTerm:
        return DictionaryTerm.from_dictionary_term_ar(item_ar)

    def _create_aggregate_root(
        self, term_input: BaseModel, library: LibraryVO
    ) -> DictionaryTermAR:
        return DictionaryTermAR.from_input_values(
            author_id=self.author_id,
            dictionary_term_vo=DictionaryTermVO.from_input_values(
                codelist_uid=term_input.codelist_uid,
                name=term_input.name,
                dictionary_id=term_input.dictionary_id,
                name_sentence_case=term_input.name_sentence_case,
                abbreviation=term_input.abbreviation,
                definition=term_input.definition,
            ),
            library=library,
            generate_uid_callback=self.repository.generate_uid,
            term_exists_by_name_callback=self.repository.term_exists_by_name,
        )

    def _edit_aggregate(
        self, item: DictionaryTermAR, term_input: BaseModel
    ) -> DictionaryTermAR:
        item.edit_draft(
            author_id=self.author_id,
            change_description=term_input.change_description,
            dictionary_term_vo=DictionaryTermVO.from_input_values(
                codelist_uid=item.dictionary_term_vo.codelist_uid,
                name=term_input.name,
                dictionary_id=term_input.dictionary_id,
                name_sentence_case=term_input.name_sentence_case,
                abbreviation=term_input.abbreviation,
                definition=term_input.definition,
            ),
            term_exists_by_name_callback=self.repository.term_exists_by_name,
        )
        return item

    @staticmethod
    def get_table_schema() -> TableSchema:
        return build_table_schema(
            DictionaryTerm, search_modes=(SearchMode.CONTAINS, SearchMode.WORD)
        )

    @db.transaction
    def get_all_dictionary_terms(
        self,
        codelist_uid: str,
        sort_by: dict[str, bool] | None = None,
        page_number: int = 1,
        page_size: int = 0,
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        total_count: bool = False,
        search: str | None = None,
        search_fields: str | None = None,
        search_mode: SearchMode = SearchMode.CONTAINS,
    ) -> GenericFilteringReturn[DictionaryTerm]:
        """
        Returns the terms of a dictionary codelist matching the filters and the search.

        :param search: If provided, only the terms found by the search are returned.
        :param search_fields: Comma-separated keys of the fields to search, among those the schema
            of the listing allows for the search mode. By default the fields searched by default.
        :param search_mode: How to search: `contains` (case-insensitive substring) or `word` (whole words only).
        """
        fields: list[str] = []
        if search:
            fields = resolve_search_fields(
                self.get_table_schema(), search_mode, search_fields
            )

        item_ars, total = self.repository.find_all(
            codelist_uid=codelist_uid,
            sort_by=sort_by,
            filter_by=filter_by,
            filter_operator=filter_operator,
            page_number=page_number,
            page_size=page_size,
            total_count=total_count,
            search_term=search,
            search_fields=fields,
            search_whole_words=search_mode == SearchMode.WORD,
        )

        items = [
            self._transform_aggregate_root_to_pydantic_model(dictionary_term_ar)
            for dictionary_term_ar in item_ars
        ]
        return GenericFilteringReturn(items=items, total=total)

    def get_distinct_values_for_header(
        self,
        codelist_uid: str,
        field_name: str,
        search_string: str = "",
        filter_by: dict[str, dict[str, Any]] | None = None,
        filter_operator: FilterOperator = FilterOperator.AND,
        page_size: int = 10,
    ) -> list[str]:
        # First, check that attributes provided for filtering exist in the return class
        # Properties can be nested => check if root property exists in class
        if not is_attribute_in_model(
            field_name.split(".", maxsplit=1)[0], DictionaryTerm
        ):
            raise ValidationException(
                msg=f"Invalid field name specified in the filter dictionary : {field_name}"
            )

        return self.repository.get_distinct_headers(
            codelist_uid=codelist_uid,
            field_name=field_name,
            search_string=search_string,
            filter_by=filter_by,
            filter_operator=filter_operator,
            page_size=page_size,
        )

    @db.transaction
    def get_by_uid(self, term_uid: str) -> DictionaryTerm:
        item = self._find_by_uid_or_raise_not_found(term_uid=term_uid)
        return self._transform_aggregate_root_to_pydantic_model(item)

    def _find_by_uid_or_raise_not_found(
        self, term_uid: str, for_update: bool = False
    ) -> DictionaryTermAR:
        item = self.repository.find_by_uid_2(uid=term_uid, for_update=for_update)

        NotFoundException.raise_if(
            item is None,
            msg=f"{self.aggregate_class.__name__} with UID '{term_uid}' doesn't exist or there's no version with requested status or version number.",
        )

        return item

    @db.transaction
    def get_version_history(self, term_uid: str) -> list[BaseModel]:
        if self.version_class is not None:
            all_versions = self.repository.get_all_versions_2(term_uid)

            NotFoundException.raise_if(
                all_versions is None, self.aggregate_class.__name__, term_uid
            )

            versions = [
                self._transform_aggregate_root_to_pydantic_model(
                    dictionary_term_ar
                ).model_dump()
                for dictionary_term_ar in all_versions
            ]
            return calculate_diffs(versions, self.version_class)
        return []

    @db.transaction
    def create(self, term_input: BaseModel) -> BaseModel:
        BusinessLogicException.raise_if_not(
            self._repos.dictionary_codelist_generic_repository.codelist_exists(
                normalize_string(term_input.codelist_uid)
            ),
            msg=f"Dictionary Codelist with UID '{term_input.codelist_uid}' doesn't exist.",
        )

        BusinessLogicException.raise_if_not(
            self._repos.library_repository.library_exists(
                normalize_string(term_input.library_name)
            ),
            msg=f"Library with Name '{term_input.library_name}' doesn't exist.",
        )

        library_vo = LibraryVO.from_input_values_2(
            library_name=term_input.library_name,
            is_library_editable_callback=is_library_editable,
        )
        dictionary_term_ar = self._create_aggregate_root(
            term_input=term_input, library=library_vo
        )
        self.repository.save(dictionary_term_ar)

        return self._transform_aggregate_root_to_pydantic_model(dictionary_term_ar)

    @db.transaction
    def create_new_version(self, term_uid: str) -> BaseModel:
        item = self._find_by_uid_or_raise_not_found(term_uid=term_uid, for_update=True)
        item.create_new_version(author_id=self.author_id)
        self.repository.save(item)
        return self._transform_aggregate_root_to_pydantic_model(item)

    @db.transaction
    def edit_draft(self, term_uid: str, term_input: BaseModel) -> BaseModel:
        item = self._find_by_uid_or_raise_not_found(term_uid=term_uid, for_update=True)
        fill_missing_values_in_base_model_from_reference_base_model(
            base_model_with_missing_values=term_input,
            reference_base_model=self._transform_aggregate_root_to_pydantic_model(item),
        )
        item = self._edit_aggregate(item=item, term_input=term_input)
        self.repository.save(item)
        return self._transform_aggregate_root_to_pydantic_model(item)

    @db.transaction
    def approve(self, term_uid: str) -> BaseModel:
        item = self._find_by_uid_or_raise_not_found(term_uid=term_uid, for_update=True)
        item.approve(author_id=self.author_id)
        self.repository.save(item)
        return self._transform_aggregate_root_to_pydantic_model(item)

    @db.transaction
    def inactivate_final(self, term_uid: str) -> BaseModel:
        item = self._find_by_uid_or_raise_not_found(term_uid, for_update=True)
        item.inactivate(author_id=self.author_id)
        self.repository.save(item)
        return self._transform_aggregate_root_to_pydantic_model(item)

    @db.transaction
    def reactivate_retired(self, term_uid: str) -> BaseModel:
        item = self._find_by_uid_or_raise_not_found(term_uid, for_update=True)
        item.reactivate(author_id=self.author_id)
        self.repository.save(item)
        return self._transform_aggregate_root_to_pydantic_model(item)

    @db.transaction
    def soft_delete(self, term_uid: str) -> None:
        item = self._find_by_uid_or_raise_not_found(term_uid, for_update=True)
        item.soft_delete()
        self.repository.save(item)
