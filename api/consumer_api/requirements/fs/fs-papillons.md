# Overview

This document describes a set of GET endpoints in the OpenStudyBuilder Consumer API, which expose information about various OpenStudyBuilder entities in the format suitable for SDTM generation.

Detailed API specification of each endpoint is found in the `consumer_api/openapi.json` file.

# Schedule of Activities

## FS-ConsumerApi-Papillons-Soa-Get-010 [`URS-ConsumerApi-Studies-Papillons`]

Consumers must be able to retrieve SoA in the Papillons-suitable format by calling the `GET /papillons/soa` endpoint.

### Request

Consumer must send `project` and `study_number` query parameters.

Endpoint must support the following optional query parameters:

- subpart
- study_version_number
- datetime

### Response

Response must include information about schedule of activities, i.e. matrix of activites (topic codes) and visits for the specified study and study version or datetime.

### Test coverage

| Test File                    | Test Function          |
| ---------------------------- | ---------------------- |
| tests/v1/test_api_studies.py | test_get_papillons_soa |

# Trial Summary

## FS-ConsumerApi-Papillons-TrialSummary-Get-010 [`URS-ConsumerApi-Studies-Papillons`]

Consumers must be able to retrieve the SDTM Trial Summary (TS) rows of a released study version in the Papillons-suitable format by calling the `GET /papillons/trial-summary` endpoint.

### Request

Consumer must send the `study_uid` query parameter.

Endpoint must support the following optional query parameters:

- study_value_version
- datetime
- page_size
- page_number

If both `study_value_version` and `datetime` are omitted, the latest released study version must be used. `study_value_version` must select that released version; `datetime` must select the latest version released at or before that datetime; if none was released by then, the response must be an empty list. A `study_value_version` that is not a released version must return 404. Providing both must be refused with 400.

### Response

Response must include the TS rows (`STUDYID`, `DOMAIN`, `TSSEQ`, `TSPARMCD`, `TSPARM`, `TSVAL`, `TSVALNF`, `TSVALCD`, `TSVCDREF`, `TSVCDVER`) of the selected released version, equal to the main API's SDTM TS listing for the same version, with `TSSEQ` numbered 1, 2, ... within each `TSPARMCD`, together with the study version used.

A parameter with a null flavor must have `TSVALNF` set and `TSVAL`, `TSVALCD` and `TSVCDREF` empty.

An unknown study must return 404. A study without a released version must return an empty list.

### Test coverage

| Test File                                 | Test Function                                                       |
| ----------------------------------------- | ------------------------------------------------------------------- |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_defaults_to_latest_released_version              |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_selects_released_version_by_study_value_version  |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_selects_released_version_by_datetime             |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_refuses_version_and_datetime_together_400        |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_datetime_after_latest_lock_selects_latest_release |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_datetime_while_first_release_locked_selects_it    |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_datetime_before_any_release_is_empty             |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_malformed_datetime_400                           |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_nonexistent_study_value_version_is_404           |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_unreleased_study_value_version_is_404            |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_rows_match_main_ts_listing_plus_tsseq            |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_tsseq_numbered_within_each_tsparmcd              |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_pagination_slices_the_rows                       |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_null_flavour_only_in_tsvalnf                     |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_unknown_study_is_404                             |
| tests/v1/test_papillons_trial_summary.py  | test_trial_summary_study_without_released_version_is_empty          |

# Non-Standard Variables

## FS-ConsumerApi-Papillons-NonStandardVariables-Get-010 [`URS-ConsumerApi-Library-Papillons-NonStandardVariables`]

Consumers must be able to retrieve Non-Standard Variables in the MMA SDTM_QNAM import format by calling the `GET /papillons/non-standard-variables` endpoint.

### Request

The endpoint takes no parameters and returns the full, unpaged set of results.

### Response

Response must be a `text/csv` document, `|`-delimited, containing one row per Final Non-Standard Variable whose Data Type belongs to the SEMTCDT (Semantic Data Type) codelist, using the MMA SDTM_QNAM column set (`cd_list_id`, `cd_val`, `cd_val_lb`, `cd_val_short_lb`, `cd_val_desc`, `sdtm_qnam_data_type`, `sdtm_qnam_length`, `sdtm_qnam_ct`, `sdtm_qnam_algorithm`, `sdtm_qnam_multiple`, `sdtm_qnam_qorig`, `cd_val_std`, `cd_list_val_status`).

The `sdtm_qnam_data_type` column must hold the NSVXMLDT (NSV XML Data Type) equivalent of the variable's SEMTCDT data type, resolved by walking the `IS_SPECIALIZATION_OF` relationship up to the nearest NSVXMLDT-tagged ancestor.

The `sdtm_qnam_qorig` column must hold the MMA QORIG value derived from the variable's origin type and origin source, or an empty string if the pair has no MMA mapping.

Only Non-Standard Variables in Final status must be included.

### Test coverage

| Test File                                         | Test Function                                       |
| -------------------------------------------------- | ---------------------------------------------------- |
| tests/v1/test_papillons_non_standard_variables.py  | test_response_is_csv_with_expected_header            |
| tests/v1/test_papillons_non_standard_variables.py  | test_export_contains_exactly_the_created_final_nsvs  |
| tests/v1/test_papillons_non_standard_variables.py  | test_row_matches_exact_expected_values               |
| tests/v1/test_papillons_non_standard_variables.py  | test_zero_length_nsv_is_not_collapsed_to_empty_string |
| tests/v1/test_papillons_non_standard_variables.py  | test_unmapped_origin_pair_resolves_to_empty_qorig    |
| tests/v1/test_papillons_non_standard_variables.py  | test_semtcdt_to_nsv_xml_dt_traversal_zero_hop        |
| tests/v1/test_papillons_non_standard_variables.py  | test_semtcdt_to_nsv_xml_dt_traversal_two_hops        |
| tests/v1/test_papillons_non_standard_variables.py  | test_unknown_semtcdt_term_resolves_to_none           |

## FS-ConsumerApi-Papillons-DataTypeMapping-Get-010 [`URS-ConsumerApi-Library-Papillons-NonStandardVariables`]

Consumers must be able to resolve a single SEMTCDT (Semantic Data Type) term to its NSVXMLDT (NSV XML Data Type) equivalent by calling the `GET /papillons/data-type-mapping/{semtcdt_term}` endpoint.

### Request

Consumer must send the SEMTCDT term's submission value as the `semtcdt_term` path parameter, e.g. `code`, `ctTerm`, `text`.

### Response

Response must include the requested `semtcdt_term` and the resolved `nsv_xml_term`, using the same `IS_SPECIALIZATION_OF` traversal as the `sdtm_qnam_data_type` column of `GET /papillons/non-standard-variables`. If the term cannot be resolved to an NSVXMLDT ancestor, or does not exist, `nsv_xml_term` must be `null`.

### Test coverage

| Test File                                         | Test Function                                         |
| -------------------------------------------------- | ------------------------------------------------------ |
| tests/v1/test_papillons_non_standard_variables.py  | test_data_type_mapping_endpoint_resolves_known_terms   |
| tests/v1/test_papillons_non_standard_variables.py  | test_data_type_mapping_endpoint_unknown_term_returns_null |

# Study Metadata

## FS-ConsumerApi-Papillons-StudyMetadata-AuxiliaryDevices-Get-010 [`URS-ConsumerApi-Studies-Papillons`]

Consumers must be able to retrieve the auxiliary devices selected for a study by calling the `GET /papillons/study-metadata` endpoint.

### Request

Same parameters as the rest of `GET /papillons/study-metadata`: `project_id` and `study_number`, optionally `subpart` and one of `study_version_number` or `datetime`.

### Response

Response must include an `auxiliary_devices` list, ordered by `order`. Each item must hold the selection `uid`, its `order`, the device CT term from the `DEVICE_DEF` codelist as a conflict-aware CT term object (`device`), and the term's SDTM `algorithm` text, resolved at the study's CT package date.

### Test coverage

| Test File                             | Test Function                                              |
| ------------------------------------- | ---------------------------------------------------------- |
| tests/v1/test_api_study_metadata.py   | test_get_study_metadata_returns_200_and_shape              |
| tests/v1/test_api_study_metadata.py   | test_get_study_metadata_auxiliary_devices_shape_and_content |

## FS-ConsumerApi-Papillons-StudyMetadata-MeddraVersions-Get-010 [`URS-ConsumerApi-Studies-Papillons`]

Consumers must be able to retrieve the MedDRA version selected for a study by calling the `GET /papillons/study-metadata` endpoint.

### Request

Same parameters as the rest of `GET /papillons/study-metadata`: `project_id` and `study_number`, optionally `subpart` and one of `study_version_number` or `datetime`.

### Response

Response must include a `meddra_version` object (`null` when the study has none), holding only a dictionary term from the MedDRA library; selections of other dictionaries (e.g. SNOMED) must not appear. A study has at most one MedDRA version. It must hold the selection `uid`, its `order`, its `description`, and the selected MedDRA version term (`term`) with its `term_uid`, `name`, `dictionary_id` (the version, e.g. `27.1`), dictionary codelist (`codelist_uid`, `codelist_name`) and `library_name`.

### Test coverage

| Test File                             | Test Function                                                       |
| ------------------------------------- | ------------------------------------------------------------------- |
| tests/v1/test_api_study_metadata.py   | test_get_study_metadata_returns_200_and_shape                       |
| tests/v1/test_api_study_metadata.py   | test_get_study_metadata_meddra_version_shape_and_content           |

## FS-ConsumerApi-Papillons-StudyMetadata-Subgroups-Get-010 [`URS-ConsumerApi-Studies-Papillons`]

Consumers must be able to retrieve the subgroup factors selected for a study, with their subgroup levels, by calling the `GET /papillons/study-metadata` endpoint.

### Request

Same parameters as the rest of `GET /papillons/study-metadata`: `project_id` and `study_number`, optionally `subpart_acronym` and one of `study_value_version` or `datetime`.

### Response

Response must include a `subgroup_factors` list, ordered by `order`. Each item must hold the factor `uid`, `order`, `name`, `short_name`, `code`, `desc`, the library activity instance measuring the factor (`activity_instance` with `uid`, `name`, `nci_concept_id`, `nci_concept_name`, `param_code`, `topic_code` and `version`, null when not set) and its `subgroup_levels`, ordered by level order.

Each subgroup level must hold the level `uid`, `order`, `name`, `short_name`, `code`, `desc` and the selected data response value term (`data_response_value`, null when not set), resolved with its codelist at the study's CT package date like other CT terms in this response. Levels are only returned nested in their factor; there is no standalone list of subgroup levels.

### Test coverage

| Test File                           | Test Function                                         |
| ----------------------------------- | ----------------------------------------------------- |
| tests/v1/test_api_study_metadata.py | test_get_study_metadata_returns_200_and_shape         |
| tests/v1/test_api_study_metadata.py | test_get_study_metadata_subgroup_factors_and_levels   |

## FS-ConsumerApi-Papillons-StudyMetadata-DesignPopulations-Get-010 [`URS-ConsumerApi-Studies-Papillons`]

Consumers must be able to retrieve the design populations defined for a study, with the study cohorts linked to them, by calling the `GET /papillons/study-metadata` endpoint.

### Request

Same parameters as the rest of `GET /papillons/study-metadata`: `project_id` and `study_number`, optionally `subpart_acronym` and one of `study_value_version` or `datetime`.

### Response

Response must include a `design_populations` list, ordered by `order`. Each item must hold the population `uid`, `order`, `group_id`, `name`, `definition`, `notes`, `population_type` (`GENERAL` or `STUDY_BRANCHING`), the library activity instance linked to the population (`activity_instance` with `uid`, `name`, `nci_concept_id`, `nci_concept_name`, `param_code`, `topic_code` and `version`, null when not set) and its `cohorts`, ordered by cohort order.

Each nested cohort must hold the cohort `uid`, `order`, `name`, `short_name`, `code`, `no_subject`, `desc` and the selected data response value term (`data_response_value`, null when not set), resolved with its codelist at the study's CT package date like other CT terms in this response. Only cohorts linked to the population are nested in it; a population without linked cohorts has an empty `cohorts` list. The existing top-level `cohorts` list is unchanged and continues to list all study cohorts.

### Test coverage

| Test File                           | Test Function                                              |
| ----------------------------------- | ---------------------------------------------------------- |
| tests/v1/test_api_study_metadata.py | test_get_study_metadata_returns_200_and_shape              |
| tests/v1/test_api_study_metadata.py | test_get_study_metadata_design_populations_with_cohorts    |

## FS-ConsumerApi-Papillons-StudyMetadata-Compounds-Get-010 [`URS-ConsumerApi-Studies-Papillons`]

Consumers must be able to retrieve the compounds selected for a study, and the dosings of those compounds, by calling the `GET /papillons/study-metadata` endpoint.

### Request

Same parameters as the rest of `GET /papillons/study-metadata`: `project_id` and `study_number`, optionally `subpart_acronym` and one of `study_value_version` or `datetime`.

### Response

Response must include a `compounds` list, ordered by compound `order`. Each item must hold the study compound `uid`, its `order`, the library compound (`compound_uid`, `compound_name`), the type of treatment as a conflict-aware CT term object (`type_of_treatment`, null when not set), the dosage forms of the compound's pharmaceutical products as a list of conflict-aware CT term objects (`dosage_forms`, empty when there are none), and `other_information`.

Response must include a `compound_dosings` list, ordered by dose `order`. Dose order is numbered across all the study's dosings, not per compound. Each item must hold the dosing `uid`, its `order`, the study compound it belongs to (`study_compound_uid`, which joins to `compounds[].uid`) and its study element (`element_uid`, which joins to `elements[].uid`).

The dose and the dose frequency of a dosing are each either a library value or study level free text, never both. Both sides must be returned, with the unused side null:

- dose: `dose_value`, `dose_unit_uid` and `dose_unit_name`, or `free_text_dose_value`
- dose frequency: `dose_frequency` as a conflict-aware CT term object, or `free_text_dose_frequency`

Each dosing must also hold the activity instance used to collect the dose, when set: its library uid (`dose_collection_activity_instance_uid`), its name (`dose_collection_activity_instance_name`) and its topic code (`dose_collection_topic_cd`, the same value `GET /papillons/soa` returns as `topic_cd`).

CT terms are resolved at the study's CT package date. The compound name and the dose unit name are the current library names.

### Test coverage

| Test File                             | Test Function                                       |
| ------------------------------------- | --------------------------------------------------- |
| tests/v1/test_api_study_metadata.py   | test_get_study_metadata_returns_200_and_shape       |
| tests/v1/test_api_study_metadata.py   | test_get_study_metadata_compounds_shape_and_content |
| tests/v1/test_api_study_metadata.py   | test_get_study_metadata_compounds_locked_version    |

# Topic Code Definitions

## FS-ConsumerApi-Papillons-TopicCdDef-Get-010 [`URS-ConsumerApi-Library-Papillons-TopicCodeDefinitions`]

Consumers must be able to retrieve a paginated list of topic code definitions (`TOPIC_CD_DEF`) by calling the `GET /papillons/topic-cd-def` endpoint.

### Request

Endpoint must support the optional `datetime` query parameter (ISO 8601 format, e.g. `2021-01-01T09:00:00Z`; a value that is not an ISO 8601 date and time, such as a number, or has no timezone is rejected with a 400 error). If specified, the latest Final version of each activity instance that had started by that moment is used, and instances without a Final version by then are omitted; otherwise the latest Final version is used. A newer Draft or later retirement does not remove an instance that already had a Final version by the requested moment, while instances first finalized later remain omitted. With `datetime` only the activity instance version is time-travelled: activity item classes, CT terms, units and Activity Instance Classes are read in their current state.

It must be possible to sort items by `lb`, `topic_cd` and `short_topic_cd` fields, in ascending or descending order. Default sorting is by `lb` ascending.

### Response

Response must include one item per library activity instance that has a Final version, with the following fields: `uid`, `lb`, `topic_cd`, `short_topic_cd`, `description`, `molecular_weight`, `sas_display_format`, `general_domain_class`, `sub_domain_class`, `sub_domain_type`, `cat`, `sub_cat`, `catgo_resp_list`, `convert_to_us_conv_unit`, `version`, `status`, `std_unit`, `topic_cd_type` and `unit_dimension`.

- `cat` and `sub_cat` hold the category and subcategory of the activity instance (from the `finding_`, `intervention_` or `event_` category/subcategory activity items): the name of the selected CT term, or the item's text value when the item holds text.
- `catgo_resp_list` holds the submission value of the response codelist selected on the `categoric_finding_original_result` activity item.
- `convert_to_us_conv_unit` is `true` if any unit of the instance is a US conventional unit, `false` if it has units but none is US conventional, and `null` if it has no units.
- `version` and `status` come from the Final version listed: the highest approved version number and its status (`Final`). A newer unapproved Draft does not change them, and a Retired instance is still listed with its last Final version.
- `general_domain_class` and `sub_domain_class` are the names of Activity Instance Classes, returned as stored. They are found by following the instance's activity items to their activity item classes and from there to the Activity Instance Classes those are attached to (each class points to its parent through `PARENT_CLASS`). `general_domain_class` is the class at level 2 (e.g. `Finding`, `Event`, `Intervention`) and `sub_domain_class` the class at level 3 (e.g. `NumericFindings`, `CategoricFindings`, `TextualFindings`). Only classes in the instance's own class lineage (its Activity Instance Class and that class's ancestors) are considered, so an activity item class attached to several sibling branches (for example `location`) cannot classify the instance under another branch. Both are `null` if no such class is found, for example when the instance has no activity items. When several remain, the alphabetically first name is returned. The same rule makes the item-based columns (`cat`, `sub_cat`, `catgo_resp_list`, `std_unit`, `unit_dimension`) deterministic.
- `sub_domain_type` is not part of the class hierarchy and still comes from legacy node labels. It is always set and is one of `Compound`, `LaboratoryActivity`, `RatingScale` or `Other`; instances created through the API do not carry the labels, so it is `Other` for them.
- `std_unit` holds the name of the standard unit, `unit_dimension` the submission value of the unit dimension term, and `topic_cd_type` the name of the activity instance class.

`uid`, `sub_domain_type`, `version` and `status` are always set. The other fields are `null` when the activity instance has no corresponding data.

Activity instances that have never been approved (Draft only) must not be included.

### Test coverage

| Test File                                  | Test Function                                           |
| ------------------------------------------ | ------------------------------------------------------- |
| tests/v1/test_papillons_topic_cd_def.py    | test_data |
| tests/v1/test_papillons_topic_cd_def.py    | test_response_shape |
| tests/v1/test_papillons_topic_cd_def.py    | test_lists_final_instances_only |
| tests/v1/test_papillons_topic_cd_def.py    | test_row_matches_created_values |
| tests/v1/test_papillons_topic_cd_def.py    | test_fixture_exercises_every_column_variant |
| tests/v1/test_papillons_topic_cd_def.py    | test_molecular_weight_zero_is_not_collapsed_to_null |
| tests/v1/test_papillons_topic_cd_def.py    | test_terms_give_names_for_categories_and_submission_values_for_dimension |
| tests/v1/test_papillons_topic_cd_def.py    | test_classification_follows_item_classes_up_the_class_hierarchy |
| tests/v1/test_papillons_topic_cd_def.py    | test_classification_ignores_item_classes_shared_with_other_class_branches |
| tests/v1/test_papillons_topic_cd_def.py    | test_newer_unapproved_draft_does_not_hide_final_version |
| tests/v1/test_papillons_topic_cd_def.py    | test_retired_instance_is_listed_with_its_final_version |
| tests/v1/test_papillons_topic_cd_def.py    | test_default_sort_is_by_label_ascending |
| tests/v1/test_papillons_topic_cd_def.py    | test_sort_order_desc_reverses_asc |
| tests/v1/test_papillons_topic_cd_def.py    | test_pages_follow_the_full_sorted_listing |
| tests/v1/test_papillons_topic_cd_def.py    | test_datetime_in_the_future_matches_the_default_listing |
| tests/v1/test_papillons_topic_cd_def.py    | test_datetime_between_two_final_versions_returns_the_earlier_one |
| tests/v1/test_papillons_topic_cd_def.py    | test_datetime_before_creation_returns_nothing |
| tests/v1/test_papillons_topic_cd_def.py    | test_invalid_parameters_are_rejected |

# Library endpoints in the Papillons group

## FS-ConsumerApi-Papillons-Library-Get-010 [`URS-ConsumerApi-Library-Papillons-Library`]

Consumers must be able to retrieve library CT codelists, CT codelist terms, activities, activity instances and activity item classes within the Papillons group by calling the following endpoints:

- `GET /papillons/ct/codelists` (same as `GET /library/ct/codelists`)
- `GET /papillons/ct/codelist-terms` (same as `GET /library/ct/codelist-terms`)
- `GET /papillons/activities` (same as `GET /library/activities`)
- `GET /papillons/activity-instances` (same as `GET /library/activity-instances`)
- `GET /papillons/activity-item-classes` (same as `GET /library/activity-item-classes`)

### Request

Each endpoint must accept the same query parameters, with the same defaults and validation, as its Library endpoint.

### Response

Each endpoint must return the same items, in the same order and shape, as its Library endpoint for the same request. Only the paths in the pagination links differ: they point to the Papillons endpoint.

### Test coverage

| Test File                          | Test Function                                      |
| ---------------------------------- | -------------------------------------------------- |
| tests/v1/test_papillons_library.py | test_papillons_items_equal_library                 |
| tests/v1/test_papillons_library.py | test_papillons_pagination_links_use_papillons_path |
| tests/v1/test_papillons_library.py | test_papillons_invalid_page_size_is_400            |
| tests/v1/test_papillons_library.py | test_papillons_routes_are_tagged_papillons         |

# CT Catalogues

## FS-ConsumerApi-Papillons-CTCatalogues-Get-010 [`URS-ConsumerApi-Library-Papillons-ControlledTerminologyPackages`]

Consumers must be able to retrieve the list of CT catalogues by calling the `GET /papillons/ct/catalogues` endpoint.

### Request

Endpoint must support the following optional query parameters:

- library_name
- page_size
- page_number

### Response

Response must be a paginated list with one item per CT catalogue: its `name`, and the `library_name` of the library that contains it (`null` when no library contains it), sorted by ascending name.

With `library_name`, only the catalogues of that library must be returned; an unknown library must return an empty page.

### Test coverage

| Test File                                         | Test Function                                                      |
| ------------------------------------------------- | ------------------------------------------------------------------ |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_catalogues_fields_and_sorted_by_name                       |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_catalogues_catalogue_without_library_has_null_library_name |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_catalogues_filter_library_name                             |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_catalogues_unknown_library_empty_page                      |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_catalogues_pagination                                      |

# CT Packages

## FS-ConsumerApi-Papillons-CTPackages-Get-010 [`URS-ConsumerApi-Library-Papillons-ControlledTerminologyPackages`]

Consumers must be able to retrieve the list of CT packages by calling the `GET /papillons/ct/packages` endpoint.

### Request

Endpoint must support the following optional query parameters:

- catalogue_name
- standards_only (default `true`)
- sponsor_only (default `false`; when `true`, it overrides `standards_only`)
- sort_by (`name`, `effective_date` or `catalogue_name`; default `name`)
- sort_order
- page_size
- page_number

### Response

Response must be a paginated list with one item per CT package and the fields `uid`, `catalogue_name`, `name`, `label`, `description`, `href`, `registration_status`, `source`, `extends_package`, `import_date`, `effective_date` and `author_username`.

By default, only standard packages (packages that extend no package) must be returned; with `sponsor_only`, only sponsor packages; with `standards_only=false`, both. With `catalogue_name`, only that catalogue's packages must be returned; an unknown catalogue must return an empty page.

### Test coverage

| Test File                                         | Test Function                                                 |
| ------------------------------------------------- | ------------------------------------------------------------- |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_default_returns_standard_packages_only       |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_sponsor_only                                 |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_standards_only_false_returns_all_with_fields |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_filter_catalogue_name                        |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_unknown_catalogue_empty_page                 |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_sorting                                      |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_sort_by_catalogue_name_differs_from_name     |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_default_sort_is_name                         |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_pagination                                   |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_invalid_sort_by_is_400                       |
| tests/v1/test_papillons_ct_catalogues_packages.py | test_ct_packages_invalid_page_size_is_400                     |
