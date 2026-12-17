"""Cypher for the SDTM Trial Summary (TS) dataset, shared by the APIs that expose it.

Used by the main API's `GET /listings/studies/{study_uid}/sdtm/ts` and by the Consumer
API's `GET /papillons/trial-summary`, so both are built from the same query. Each caller
supplies the clause that matches the study version and runs the query itself.
"""

from common.config import settings

# TS parameter term UIDs for computed/derived parameters (not from StudyField).
TS_COHORT_COUNT_TERM_UID = "C126063"
TS_ARM_COUNT_TERM_UID = "C98771"
TS_PHARMA_CLASS_TERM_UID = "C98768"
TS_RANDOMIZATION_QUOTIENT_TERM_UID = "C98775"

# Submission value for the Registry Identifier TS parameter.
TS_REGID_SUBMVAL = "REGID"

# Submission values for the treatment TS parameters, and the Type of Treatment
# terms that drive them. Other types of treatment (e.g. placebo) yield no TS row.
TS_TRT_SUBMVAL = "TRT"
TS_COMPTRT_SUBMVAL = "COMPTRT"
INVESTIGATIONAL_PRODUCT_TOT_SUBMVAL = "INVESTIGATIONAL PRODUCT TYPE OF TREATMENT"
COMPARATIVE_TREATMENT_TOT_SUBMVAL = "COMPARATIVE TREATMENT TYPE OF TREATMENT"


def build_registry_identifier_cypher_fragment(
    registry_vcdref_map: dict[str, str],
) -> tuple[str, str]:
    """Build the IN-list and CASE fragments for the registry identifier fields.

    `registry_vcdref_map` maps each registry StudyField name to its TSVCDREF.
    """
    field_names_list = ", ".join(f"'{name}'" for name in registry_vcdref_map)
    case_lines = "\n                ".join(
        f"WHEN '{name}' THEN '{ref}'" for name, ref in registry_vcdref_map.items()
    )
    return field_names_list, case_lines


def ts_parameter_join(
    term: str,
    *,
    term_ref: str | None = None,
    code: str = "(cclt:CTCodelistTerm)",
    name: str = "(nclt:CTCodelistTerm)",
) -> str:
    """Cypher joining a TS parameter term to its TSPARMCD and TSPARM codelist terms.

    Only the current HAS_TERM link (end_date IS NULL) of each codelist is kept. A
    renamed submission value leaves the old link in place with an end_date, e.g. C98768
    "Pharmacological Class of Invest. Therapy" -> "Pharmacologic Class", which would
    otherwise duplicate every row of that parameter.

    `term` is the node pattern of the CTTermRoot in the TSPARMCD join (it may bind the
    variable, label or properties); `term_ref` is how the TSPARM join refers back to
    it and defaults to `term`. `code` and `name` are the codelist term patterns.
    """
    return (
        f"MATCH (:CTCodelistRoot {{uid:'{settings.ts_parmcd_codelist_uid}'}})"
        f"-[parmcd_ht:HAS_TERM WHERE parmcd_ht.end_date IS NULL]->{code}"
        f"-[:HAS_TERM_ROOT]->{term}\n"
        f"MATCH (:CTCodelistRoot {{uid:'{settings.ts_parm_codelist_uid}'}})"
        f"-[parm_ht:HAS_TERM WHERE parm_ht.end_date IS NULL]->{name}"
        f"-[:HAS_TERM_ROOT]->{term_ref or term}"
    )


def build_ts_query(match_study_clause: str, registry_vcdref_map: dict[str, str]) -> str:
    """Return the Cypher producing the TS rows of one study version.

    `match_study_clause` must bind `sr` (StudyRoot) and `sv` (StudyValue) and use the
    `$study_uid` parameter, e.g. a match on a specific RELEASED version or on the
    LATEST one. Rows have STUDYID, DOMAIN, TSPARMCD, TSPARM, controlled_by, TSVAL,
    TSVALNF, TSVALCD, TSVCDREF and TSVCDVER, ordered by TSPARMCD and tie-breakers.

    `registry_vcdref_map` maps registry StudyField names to their TSVCDREF, see
    `FieldConfiguration.registry_identifier_vcdref_map()`. It is passed in because
    `common` must not depend on `clinical_mdr_api`.
    """
    reg_field_names, reg_case_lines = build_registry_identifier_cypher_fragment(
        registry_vcdref_map
    )
    return match_study_clause + f"""
        WITH sr, sv
        // Active substances of the study's investigational and comparative compounds,
        // collected once and reused by the TRT/COMPTRT and PCLAS branches below. They
        // are reached through the pharmaceutical products pinned on each StudyCompound,
        // so a combination product contributes one entry per ingredient.
        CALL (sv) {{
            MATCH (sv)-[:HAS_STUDY_COMPOUND]->(sc:StudyCompound)-[:HAS_TYPE_OF_TREATMENT]->(ctx:CTTermContext)-[:HAS_SELECTED_TERM]->(tot:CTTermRoot)
            MATCH (ctx)-[:HAS_SELECTED_CODELIST]->(:CTCodelistRoot)-[tot_ht:HAS_TERM WHERE tot_ht.end_date IS NULL]->(tot_clt:CTCodelistTerm)-[:HAS_TERM_ROOT]->(tot)
            WITH sc,
                CASE tot_clt.submission_value
                    WHEN '{INVESTIGATIONAL_PRODUCT_TOT_SUBMVAL}' THEN '{TS_TRT_SUBMVAL}'
                    WHEN '{COMPARATIVE_TREATMENT_TOT_SUBMVAL}' THEN '{TS_COMPTRT_SUBMVAL}'
                END AS trt_parmcd
            WHERE trt_parmcd IS NOT NULL
            MATCH (sc)-[:HAS_PHARMACEUTICAL_PRODUCT]->(:PharmaceuticalProductValue)-[:HAS_FORMULATION]->(:IngredientFormulation)
                -[:HAS_INGREDIENT]->(:Ingredient)-[:HAS_SUBSTANCE]->(:ActiveSubstanceRoot)-[:LATEST_FINAL]->(asv:ActiveSubstanceValue)
            RETURN collect(DISTINCT {{parmcd: trt_parmcd, substance: asv}}) AS treatment_substances
        }}
        CALL (sr, sv, treatment_substances) {{
        // Every TSPARMCD/TSPARM codelist join comes from ts_parameter_join.
        // --- Field-based TS parameters (driven by CTTermNameValue → MetaStudyField graph) ---
        MATCH (ts_term:CTTermRoot)-[:HAS_NAME_ROOT]->(:CTTermNameRoot)-[:LATEST_FINAL]->(tsp:CTTermNameValue)
        MATCH (tsp)-[:RELATED_STUDY_FIELD_SELECTION]->(msf:MetaStudyField)
        {ts_parameter_join("(ts_term)")}
        // Resolve the actual StudyField value for this study.
        // Regular fields match by msf.osb_field_name; Other Study Attributes
        // (which share one MetaStudyField per data type) match by tsp.name.
        OPTIONAL MATCH (sv)-->(sf:StudyField)
            WHERE sf.field_name = msf.osb_field_name
               OR (msf.osb_page_reference = '{settings.study_other_attributes_page_reference}'
                   AND sf.field_name = tsp.name
                   AND (sf)-[:HAS_META_STUDY_FIELD]->(msf))
        OPTIONAL MATCH (sf)-[:HAS_TYPE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(ctr:CTTermRoot)-->
            (ctar:CTTermAttributesRoot)-[:LATEST_FINAL]->(ctav:CTTermAttributesValue)
        OPTIONAL MATCH (ctr)-->(ctnr:CTTermNameRoot)-[:LATEST_FINAL]->(ctnv:CTTermNameValue)
        OPTIONAL MATCH (sf)-->(dtr:DictionaryTermRoot)-->(dtv:DictionaryTermValue)
        // Resolve the field's null flavor (if any) generically from the NULLFLVR
        // codelist, so TSVALNF can report any code (NA, UNK, PINF, ...), not just
        // 'NA'. nf_clt is used below to keep the null flavor out of TSVAL/TSVALCD/
        // TSVCDREF, since a field's value and its null flavor are mutually exclusive.
        OPTIONAL MATCH (sf)-[:HAS_REASON_FOR_NULL_VALUE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(nf_term:CTTermRoot)
        OPTIONAL MATCH (null_flavor_cl:CTCodelistRoot)-[:HAS_ATTRIBUTES_ROOT]->(:CTCodelistAttributesRoot)
            -[:LATEST_FINAL]->(:CTCodelistAttributesValue {{submission_value: '{settings.null_flavor_cl_submval}'}})
        OPTIONAL MATCH (null_flavor_cl)-[:HAS_TERM]->(nf_clt:CTCodelistTerm)-[:HAS_TERM_ROOT]->(nf_term)
        RETURN DISTINCT
            sv.study_id_prefix+'-'+sv.study_number AS STUDYID,
            'TS' AS DOMAIN,
            cclt.submission_value AS TSPARMCD,
            nclt.submission_value AS TSPARM,
            CASE
                WHEN tsp.reference IS NOT NULL THEN tsp.reference
                WHEN sf:StudyTimeField THEN 'Not Controlled TimeField'
                WHEN sf:StudyIntField THEN 'Not Controlled IntField'
                WHEN ctr IS NOT NULL THEN 'CDISC'
                WHEN dtr IS NOT NULL THEN 'Dictionary'
                ELSE 'Not Controlled'
            END AS controlled_by,
            CASE
                WHEN nf_clt IS NOT NULL THEN NULL
                WHEN ctnv IS NOT NULL THEN ctnv.name
                WHEN ctr IS NOT NULL THEN ctav.concept_id
                WHEN dtr IS NOT NULL THEN dtv.name
                WHEN sf IS NOT NULL AND sf.value = [] THEN NULL
                WHEN sf IS NOT NULL THEN sf.value
                ELSE NULL
            END AS TSVAL,
            CASE
                WHEN nf_clt IS NOT NULL THEN nf_clt.submission_value
                ELSE ''
            END AS TSVALNF,
            CASE
                WHEN nf_clt IS NOT NULL THEN ''
                WHEN ctr IS NOT NULL THEN ctav.concept_id
                WHEN dtr IS NOT NULL THEN dtv.dictionary_id
                ELSE ''
            END AS TSVALCD,
            CASE
                WHEN nf_clt IS NOT NULL THEN ''
                WHEN tsp.reference IS NOT NULL THEN tsp.reference
                WHEN sf:StudyTimeField THEN 'ISO8601'
                WHEN ctr IS NOT NULL THEN 'CDISC'
                WHEN dtr IS NOT NULL THEN head([(library:Library)-[:CONTAINS_DICTIONARY_TERM]->(dtr) | library.name])
                ELSE ''
            END AS TSVCDREF,
            '' AS TSVCDVER

        UNION
        // --- Registry Identifiers ---
        // Registry identifier fields (StudyTextField) all share the REGID TS parameter code.
        // Each filled registry field produces its own row; field names and TSVCDREF
        // are driven by the `registry_vcdref_map` argument.
        WITH sr, sv
        {
            ts_parameter_join(
                "(regid_term:CTTermRoot)",
                term_ref="(regid_term)",
                code=f"(regid_cclt:CTCodelistTerm {{submission_value:'{TS_REGID_SUBMVAL}'}})",
                name="(regid_nclt:CTCodelistTerm)",
            )
        }
        MATCH (sv)-->(sf:StudyTextField)
        WHERE sf.field_name IN [{reg_field_names}] AND sf.value IS NOT NULL AND sf.value <> ''
        RETURN DISTINCT
            sv.study_id_prefix+'-'+sv.study_number AS STUDYID,
            'TS' AS DOMAIN,
            regid_cclt.submission_value AS TSPARMCD,
            regid_nclt.submission_value AS TSPARM,
            CASE sf.field_name
                {reg_case_lines}
                ELSE ''
            END AS controlled_by,
            sf.value AS TSVAL,
            '' AS TSVALNF,
            '' AS TSVALCD,
            CASE sf.field_name
                {reg_case_lines}
                ELSE ''
            END AS TSVCDREF,
            '' AS TSVCDVER

        UNION
        // --- Study Objectives ---
        WITH sr, sv
        MATCH (sv)-[:HAS_STUDY_OBJECTIVE]->(so:StudyObjective)-[:HAS_OBJECTIVE_LEVEL]->(ctx:CTTermContext)-[:HAS_SELECTED_TERM]->(objlv)
            -->(octar:CTTermAttributesRoot)-[:LATEST_FINAL]->(octav:CTTermAttributesValue)
        MATCH (ctx)-[:HAS_SELECTED_CODELIST]->(clr:CTCodelistRoot)-[:HAS_TERM]-(cclt:CTCodelistTerm)-[:HAS_TERM_ROOT]->(objlv)
        MATCH (objlv)-[:HAS_ATTRIBUTES_ROOT]->(:CTTermAttributesRoot)-[:LATEST_FINAL]->(objav:CTTermAttributesValue)
        MATCH (so)-[:HAS_SELECTED_OBJECTIVE]->(obj)
        RETURN
        sv.study_id_prefix+'-'+sv.study_number AS STUDYID,
        'TS' AS DOMAIN,
        cclt.submission_value AS TSPARMCD,
        objav.preferred_term AS TSPARM,
        '' AS controlled_by,
        obj.name_plain AS TSVAL,
        '' AS TSVALNF,
        '' AS TSVALCD,
        '' AS TSVCDREF,
        '' AS TSVCDVER

        UNION
        // --- Study Endpoints ---
        WITH sr, sv
        MATCH (sv)-[:HAS_STUDY_ENDPOINT]->(send)-[:HAS_ENDPOINT_LEVEL]->(ctx:CTTermContext)-[:HAS_SELECTED_TERM]->(endplv)-->(ectar:CTTermAttributesRoot)-[:LATEST_FINAL]->(ectav:CTTermAttributesValue)
        MATCH (ctx)-[:HAS_SELECTED_CODELIST]->(clr:CTCodelistRoot)-[:HAS_TERM]-(cclt:CTCodelistTerm)-[:HAS_TERM_ROOT]->(endplv)
        MATCH (endplv)-[:HAS_ATTRIBUTES_ROOT]->(:CTTermAttributesRoot)-[:LATEST_FINAL]->(ebjav:CTTermAttributesValue)
        MATCH (send)-[:HAS_SELECTED_TIMEFRAME]->(tf:TimeframeValue)
        MATCH (send)-[:HAS_SELECTED_ENDPOINT]->(endp:EndpointValue)
        OPTIONAL MATCH (send)-[:HAS_ENDPOINT_SUB_LEVEL]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(:CTTermRoot)-[:HAS_NAME_ROOT]->(:CTTermNameRoot)-[:LATEST]->(end_sublev:CTTermNameValue)
        OPTIONAL MATCH (send)-[:HAS_SELECTED_ENDPOINT]->(end_val:EndpointValue)<--(end_roo:EndpointRoot)
        OPTIONAL MATCH (send)-[:HAS_UNIT]->(:UnitDefinitionRoot)-[:LATEST]->(uni_value:UnitDefinitionValue)-[:HAS_CT_UNIT]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(uni_ctt_roo:CTTermRoot)
        OPTIONAL MATCH (send)-[:HAS_SELECTED_TIMEFRAME]->(tim_fra_val:TimeframeValue)<--(tim_fra_roo:TimeframeRoot)
        CALL (send) {{
                OPTIONAL MATCH (send)-[:HAS_UNIT]->(:UnitDefinitionRoot)-[:LATEST]->(uni_value:UnitDefinitionValue)-[:HAS_CT_UNIT]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(uni_ctt_roo:CTTermRoot)
                OPTIONAL MATCH (send)-[:HAS_CONJUNCTION]->(con:Conjunction)
                WITH distinct send,collect(distinct uni_value.name) as units,
                CASE
                        WHEN con IS NULL THEN ", "
                        ELSE " "+con.string +" "
                end as con_string,
                CASE
                        WHEN uni_value IS NULL THEN ["",""]
                        ELSE [" (",")."]
                end as units_space
                RETURN send as send_uax, units_space[0]+ string.join([i IN units | toString(i)], con_string) + units_space[1] as unit_str
        }}
        RETURN
        DISTINCT sv.study_id_prefix+'-'+sv.study_number AS STUDYID,
        'TS' AS DOMAIN,
        cclt.submission_value AS TSPARMCD,
        ebjav.preferred_term AS TSPARM,
        '' AS controlled_by,
        endp.name_plain + unit_str +' Time frame: ' + tf.name_plain + '.'AS TSVAL,
        '' AS TSVALNF,
        '' AS TSVALCD,
        '' AS TSVCDREF,
        '' AS TSVCDVER

        UNION
        // --- Cohort count ---
        // Derived only when the study has not specified NCOHORT itself as an
        // Other Study Attribute (value or null flavor); that row then comes from
        // the field-based branch above.
        WITH sr, sv
        MATCH (tr:CTTermRoot {{uid:'{TS_COHORT_COUNT_TERM_UID}'}})-[:HAS_NAME_ROOT]->(:CTTermNameRoot)
            -[:LATEST_FINAL]->(ncohort_name:CTTermNameValue)
        WHERE NOT EXISTS {{
            MATCH (sv)-->(:StudyField {{field_name: ncohort_name.name}})-[:HAS_META_STUDY_FIELD]->
                (:MetaStudyField {{osb_page_reference: '{settings.study_other_attributes_page_reference}'}})
        }}
        MATCH (sv)-[:HAS_STUDY_COHORT]->(sch:StudyCohort)
        MATCH (tr)-->(tar:CTTermAttributesRoot)-[:LATEST_FINAL]->(tav:CTTermAttributesValue)
        {ts_parameter_join("(tr)")}
        RETURN
            sv.study_id_prefix+'-'+sv.study_number AS STUDYID,
            'TS' AS DOMAIN,
            cclt.submission_value AS TSPARMCD,
            nclt.submission_value AS TSPARM,
            '' AS controlled_by,
            count(sch) AS TSVAL,
            '' AS TSVALNF,
            '' AS TSVALCD,
            '' AS TSVCDREF,
            '' AS TSVCDVER

        UNION
        // --- Arm count (from design cells) ---
        WITH sr, sv
        CALL
            {{
            WITH sr, sv
            WITH sr as inner_sr, sv as innver_sv
            MATCH (innver_sv)-[:HAS_STUDY_ELEMENT]->(se:StudyElement),
            (se)-[:STUDY_ELEMENT_HAS_DESIGN_CELL]-(sd:StudyDesignCell)-[:HAS_STUDY_DESIGN_CELL]-(innver_sv),
            (sd)-[:STUDY_EPOCH_HAS_DESIGN_CELL]-(sep:StudyEpoch)-[:HAS_STUDY_EPOCH]-(innver_sv),
            (innver_sv) -[:HAS_STUDY_ARM] -(sar:StudyArm)-[:STUDY_ARM_HAS_DESIGN_CELL]-(sd)
            OPTIONAL MATCH (innver_sv) -[:HAS_STUDY_BRANCH_ARM]-(sba:StudyBranchArm)-[:STUDY_BRANCH_ARM_HAS_DESIGN_CELL] -(sd)
            OPTIONAL MATCH (sep)-[:HAS_EPOCH]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(:CTTermRoot)-[:HAS_NAME_ROOT]-(:CTTermNameRoot)-[:LATEST]->(sep_term:CTTermNameValue)
            MATCH (tr:CTTermRoot {{uid:'{TS_ARM_COUNT_TERM_UID}'}})-->(tar:CTTermAttributesRoot)-[:LATEST_FINAL]->(tav:CTTermAttributesValue)
            {ts_parameter_join("(tr)")}
            RETURN distinct inner_sr,innver_sv, sar,sba, tav, cclt, nclt
            union all
            WITH sr, sv
            WITH sr as inner_sr, sv as innver_sv
            MATCH (innver_sv)-[:HAS_STUDY_ELEMENT]->(se:StudyElement),
            (se)-[:STUDY_ELEMENT_HAS_DESIGN_CELL]-(sd:StudyDesignCell)-[:HAS_STUDY_DESIGN_CELL]-(innver_sv),
            (sd)-[:STUDY_EPOCH_HAS_DESIGN_CELL]-(sep:StudyEpoch)-[:HAS_STUDY_EPOCH]-(innver_sv),
            (innver_sv) -[:HAS_STUDY_BRANCH_ARM]-(sba:StudyBranchArm)-[:STUDY_BRANCH_ARM_HAS_DESIGN_CELL] -(sd),
            (sba)-[:STUDY_ARM_HAS_BRANCH_ARM]-(sar:StudyArm)-[:HAS_STUDY_ARM]-(innver_sv)
            OPTIONAL MATCH (sep)-[:HAS_EPOCH]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(:CTTermRoot)-[:HAS_NAME_ROOT]-(:CTTermNameRoot)-[:LATEST]-(sep_term:CTTermNameValue)
            MATCH (tr:CTTermRoot {{uid:'{TS_ARM_COUNT_TERM_UID}'}})-->(tar:CTTermAttributesRoot)-[:LATEST_FINAL]->(tav:CTTermAttributesValue)
            {ts_parameter_join("(tr)")}
            RETURN distinct inner_sr,innver_sv, sar,sba, tav, cclt, nclt
            }}
        with   tav, inner_sr, innver_sv, count(*) as counter, cclt, nclt
        return
            innver_sv.study_id_prefix+'-'+innver_sv.study_number AS STUDYID,
            'TS' AS DOMAIN,
            cclt.submission_value AS TSPARMCD,
            nclt.submission_value AS TSPARM,
            '' AS controlled_by,
            counter AS TSVAL,
            '' AS TSVALNF,
            '' AS TSVALCD,
            '' AS TSVCDREF,
            '' AS TSVCDVER

        UNION
        // --- Investigational (TRT) and comparative (COMPTRT) treatments ---
        // One row per distinct active substance. TSVAL is the first non-empty of INN,
        // short number, long number, analyte number, and finally the UNII name so that
        // an ingredient carrying only a UNII is not dropped.
            WITH sr, sv, treatment_substances
            UNWIND treatment_substances AS treatment_substance
            WITH sv, treatment_substance.parmcd AS trt_parmcd, treatment_substance.substance AS asv
            OPTIONAL MATCH (asv)-[:HAS_UNII_VALUE]->(unii_root:DictionaryTermRoot)-[:LATEST_FINAL]->(unii_val:DictionaryTermValue)
            OPTIONAL MATCH (unii_root)<-[:CONTAINS_DICTIONARY_TERM]-(unii_lib:Library)
            {
            ts_parameter_join(
                "(trt_term:CTTermRoot)",
                term_ref="(trt_term)",
                code="(cclt:CTCodelistTerm {submission_value: trt_parmcd})",
            )
        }
            RETURN DISTINCT
                sv.study_id_prefix+'-'+sv.study_number as STUDYID,
                'TS' as DOMAIN,
                cclt.submission_value as TSPARMCD,
                nclt.submission_value as TSPARM,
                '' AS controlled_by,
                CASE
                    WHEN asv.inn IS NOT NULL AND asv.inn <> '' THEN asv.inn
                    WHEN asv.short_number IS NOT NULL AND asv.short_number <> '' THEN asv.short_number
                    WHEN asv.long_number IS NOT NULL AND asv.long_number <> '' THEN asv.long_number
                    WHEN asv.analyte_number IS NOT NULL AND asv.analyte_number <> '' THEN asv.analyte_number
                    ELSE unii_val.name
                END as TSVAL,
                '' AS TSVALNF,
                coalesce(unii_val.dictionary_id, '') as TSVALCD,
                coalesce(unii_lib.name, '') as TSVCDREF,
                '' AS TSVCDVER

        UNION
        // --- Pharmacological class (from investigational products) ---
        // CDISC defines PCLAS for the investigational therapy only, so comparators
        // are excluded. One row per distinct MED-RT class across all ingredients.
            WITH sr, sv, treatment_substances
            UNWIND treatment_substances AS treatment_substance
            WITH sv, treatment_substance.parmcd AS trt_parmcd, treatment_substance.substance AS asv
            WHERE trt_parmcd = '{TS_TRT_SUBMVAL}'
            MATCH (asv)-[:HAS_UNII_VALUE]->(:DictionaryTermRoot)-[:LATEST_FINAL]->(:DictionaryTermValue)
                -[:HAS_PCLASS]->(pclass_root:DictionaryTermRoot)-[:LATEST_FINAL]->(medrt:DictionaryTermValue)
            MATCH (pclass_root)<-[:CONTAINS_DICTIONARY_TERM]-(lib:Library)
            {
            ts_parameter_join(
                f"(tr:CTTermRoot {{uid:'{TS_PHARMA_CLASS_TERM_UID}'}})",
                term_ref="(tr)",
            )
        }
            RETURN DISTINCT
                sv.study_id_prefix+'-'+sv.study_number as STUDYID,
                'TS' as DOMAIN,
                cclt.submission_value as TSPARMCD,
                nclt.submission_value as TSPARM,
                '' AS controlled_by,
                medrt.name as TSVAL,
                '' AS TSVALNF,
                medrt.dictionary_id as TSVALCD,
                lib.name as TSVCDREF,
                '' AS TSVCDVER

        UNION
        // --- Randomization quotient ---
            WITH sr, sv
            match (:CTTermRoot{{uid : 'C49488'}})<-[:HAS_SELECTED_TERM]-(:CTTermContext)<-[:HAS_TYPE]-(sf:StudyField {{ field_name : 'is_trial_randomised'}}),
            (sf)-[:HAS_BOOLEAN_FIELD]-(sv)
            match (init_arms:StudyArm)-[:HAS_STUDY_ARM]-(sv)
            with distinct init_arms, sv
            with count( init_arms) as counter_arms,  sum( init_arms.number_of_subjects) as all_num_sub, sv
            where counter_arms>1
            with all_num_sub, sv
            call{{
                with sv
                match (inv_arms:StudyArm)-[:HAS_STUDY_ARM]-(sv)
                match (inv_arms)-[:HAS_ARM_TYPE]->(st:CTTermContext)-[:HAS_SELECTED_TERM]->
                  (:CTTermRoot)-[:HAS_NAME_ROOT]-(:CTTermNameRoot)-[:LATEST_FINAL]-(:CTTermNameValue{{name:"Investigational Arm"}})
                with collect(distinct inv_arms) as collected_inv_arms
                unwind collected_inv_arms as unwind_inv_arms
                with sum( unwind_inv_arms.number_of_subjects) as inv_num_sub
                return inv_num_sub
            }}
            with all_num_sub, inv_num_sub, sv
            with
            case all_num_sub
                when 0 then 'NA'
                else round(toFloat(inv_num_sub)/all_num_sub,4)
            end as rand_quotient, sv
            match (tr:CTTermRoot {{uid:'{TS_RANDOMIZATION_QUOTIENT_TERM_UID}'}})-->(tar:CTTermAttributesRoot)-[:LATEST_FINAL]->(tav:CTTermAttributesValue)
            {ts_parameter_join("(tr)")}
            with tav, rand_quotient, sv, cclt, nclt
            RETURN
                sv.study_id_prefix+'-'+sv.study_number as STUDYID,
                'TS' as DOMAIN,
                cclt.submission_value as TSPARMCD,
                nclt.submission_value as TSPARM,
                '' AS controlled_by,
                rand_quotient as TSVAL,
                '' AS TSVALNF,
                '' as TSVALCD,
                '' as TSVCDREF,
                '' AS TSVCDVER

        }}
        WITH *
        WHERE TSVAL IS NOT NULL OR TSVALNF <> ''
        RETURN *
        // Tie-breakers keep rows sharing a TSPARMCD (REGID, TRT, PCLAS, ...) in a
        // stable order, since callers paginate this result in Python.
        // TSVAL mixes strings, counts and lists, hence toStringOrNull. Nulls are
        // coalesced to '' so they sort first, not last (Cypher's default).
        ORDER BY TSPARMCD, coalesce(TSPARM, ''), coalesce(toStringOrNull(TSVAL), ''),
            coalesce(TSVALCD, ''), coalesce(TSVCDREF, '')
        """
