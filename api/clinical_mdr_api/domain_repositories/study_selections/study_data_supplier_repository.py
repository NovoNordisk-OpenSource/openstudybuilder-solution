import dataclasses
from typing import Any

from neomodel import db

from clinical_mdr_api.domain_repositories._utils.helpers import (
    acquire_write_lock_study_value,
)
from clinical_mdr_api.domain_repositories.controlled_terminologies.ct_codelist_attributes_repository import (
    CTCodelistAttributesRepository,
)
from clinical_mdr_api.domain_repositories.generic_repository import (
    _manage_versioning_with_relations,
)
from clinical_mdr_api.domain_repositories.models.controlled_terminology import (
    CTTermRoot,
)
from clinical_mdr_api.domain_repositories.models.data_suppliers import (
    DataSupplierRoot,
    DataSupplierValue,
)
from clinical_mdr_api.domain_repositories.models.study import StudyRoot
from clinical_mdr_api.domain_repositories.models.study_audit_trail import (
    Create,
    Delete,
    Edit,
)
from clinical_mdr_api.domain_repositories.models.study_selections import (
    StudyActivityInstance,
    StudyDataSupplier,
)
from clinical_mdr_api.domain_repositories.study_selections.study_activity_instance_repository import (
    StudySelectionActivityInstanceRepository,
)
from clinical_mdr_api.domains.study_selections.study_data_supplier import (
    StudyDataSupplierSaveVO,
    StudyDataSupplierVO,
)
from clinical_mdr_api.utils import db_result_to_list
from common.auth.user import user
from common.config import settings
from common.exceptions import BusinessLogicException, NotFoundException


class StudyDataSupplierRepository:
    def __init__(self):
        self.author_id = user().id()

    def is_used_by_study_activity_instances(
        self, study_uid: str, study_data_supplier_uid: str
    ) -> bool:
        rs, _ = db.cypher_query(
            """
            MATCH (:StudyRoot {uid: $study_uid})-[:LATEST]->(study_value:StudyValue)
            -[:HAS_STUDY_ACTIVITY_INSTANCE]->(:StudyActivityInstance)
            -[:HAS_STUDY_DATA_SUPPLIER]->(:StudyDataSupplier {uid: $study_data_supplier_uid})
            RETURN count(*) > 0
            """,
            params={
                "study_uid": study_uid,
                "study_data_supplier_uid": study_data_supplier_uid,
            },
        )
        return bool(rs[0][0])

    @staticmethod
    def _latest_supplier_value(data_supplier_uid: str) -> DataSupplierValue:
        root = DataSupplierRoot.nodes.get_or_none(uid=data_supplier_uid)
        NotFoundException.raise_if(root is None, "Data Supplier", data_supplier_uid)
        value = root.has_latest_value.get_or_none()
        NotFoundException.raise_if(value is None, "Data Supplier", data_supplier_uid)
        return value

    def get_default_type_uid(self, data_supplier_uid: str) -> str | None:
        """Type the library data supplier is defined with, if any."""
        context = self._latest_supplier_value(
            data_supplier_uid
        ).has_data_supplier_type.get_or_none()
        term = context.has_selected_term.get_or_none() if context else None
        return term.uid if term else None

    def save(
        self,
        item: StudyDataSupplierSaveVO,
        delete_flag: bool = False,
        refresh: bool = False,
    ) -> str:
        """
        Persists a new version of the selection and returns its uid.

        Without `refresh` an existing selection keeps its supplier version, type and
        blinded flag (reorder, delete). With `refresh` they are replaced by the values of `item`;
        an omitted blinded keeps the previous value, an explicit null sets it to TBD.
        """
        acquire_write_lock_study_value(item.study_uid)
        create = item.uid is None
        study_root: StudyRoot = StudyRoot.nodes.get(uid=item.study_uid)
        study_value = study_root.latest_value.get_or_none()
        BusinessLogicException.raise_if(
            study_value is None, msg="Study doesn't have draft version."
        )

        previous = None
        if not create:
            previous = study_value.has_study_data_supplier.get_or_none(uid=item.uid)
            NotFoundException.raise_if(
                previous is None,
                msg=f"There is no selection between the Study Data Supplier with UID '{item.uid}' and the study.",
            )

        replace_content = create or refresh
        blinded = item.blinded
        if previous is not None and (
            not replace_content or not item.is_provided("blinded")
        ):
            blinded = previous.blinded
        new_node = StudyDataSupplier(
            uid=item.uid,
            order=item.order,
            accepted_version=True if replace_content else previous.accepted_version,
            blinded=blinded,
        )
        new_node.save()
        item.uid = new_node.uid

        if replace_content:
            new_node.has_data_supplier.connect(
                self._latest_supplier_value(item.data_supplier_uid)
            )
            type_uid = item.study_data_supplier_type_uid or self.get_default_type_uid(
                item.data_supplier_uid
            )
            BusinessLogicException.raise_if(
                type_uid is None,
                msg=f"Data Supplier with UID '{item.data_supplier_uid}' has no type, so a type must be provided.",
            )
            type_root = CTTermRoot.nodes.get_or_none(uid=type_uid)
            NotFoundException.raise_if(
                type_root is None, "Study Data Supplier Type", type_uid
            )
            new_node.has_study_data_supplier_type.connect(
                CTCodelistAttributesRepository().get_or_create_selected_term(
                    type_root,
                    codelist_submission_value=settings.data_supplier_type_cl_submval,
                )
            )

        if create:
            _manage_versioning_with_relations(
                study_root=study_root,
                action_type=Create,
                before=None,
                after=new_node,
                author_id=self.author_id,
            )
            new_node.study_value.connect(study_value)
            return new_node.uid

        # historical instances keep the superseded version, see _repoint_instances
        excluded: list[Any] = [StudyActivityInstance]
        if replace_content:
            excluded += [
                StudyDataSupplier.has_data_supplier,
                StudyDataSupplier.has_study_data_supplier_type,
            ]
        _manage_versioning_with_relations(
            study_root=study_root,
            action_type=Delete if delete_flag else Edit,
            before=previous,
            after=new_node,
            exclude_relationships=excluded,
            author_id=self.author_id,
        )
        if not delete_flag:
            new_node.study_value.connect(study_value)
            self._repoint_instances(item.study_uid, previous)  # type: ignore[arg-type]
        return new_node.uid

    def _repoint_instances(self, study_uid: str, before: StudyDataSupplier) -> None:
        """Instances of the latest study value follow the new supplier version.

        Each instance is re-saved through its own repository, which versions the node
        (Edit) and connects the latest supplier, so locked study values keep their instance.
        """
        rows, _ = db.cypher_query(
            f"""
            MATCH (:StudyRoot {{uid: $study_uid}})-[:LATEST]->(:StudyValue)
            -[:HAS_STUDY_ACTIVITY_INSTANCE]->(instance:StudyActivityInstance)
            -[:HAS_STUDY_DATA_SUPPLIER]->(before)
            WHERE {db.get_id_method()}(before) = $before
            RETURN instance.uid
            """,
            params={"study_uid": study_uid, "before": before.element_id},
        )
        instance_uids = {instance_uid for (instance_uid,) in rows}
        if not instance_uids:
            return
        instance_repository = StudySelectionActivityInstanceRepository()
        aggregate = instance_repository.find_by_study(study_uid, for_update=True)
        for selection in list(aggregate.study_objects_selection):
            if selection.study_selection_uid in instance_uids:
                # a copy is a new object, so save() detects it as changed
                aggregate.update_selection(dataclasses.replace(selection))
        instance_repository.save(aggregate, self.author_id)

    def retrieve(
        self,
        study_uid: str | None = None,
        study_data_supplier_uid: str | None = None,
        study_value_version: str | None = None,
    ):
        if study_value_version is None:
            if study_uid is not None:
                query = "MATCH (study_root:StudyRoot {uid:$study_uid})-[:LATEST]->(study_value:StudyValue)"
            else:
                query = (
                    "MATCH (study_root:StudyRoot)-[:LATEST]->(study_value:StudyValue)"
                )
            query += f"""OPTIONAL MATCH (study_value)-[:HAS_STUDY_STANDARD_VERSION]->(:StudyStandardVersion)-[:HAS_CT_PACKAGE]->(ct_package:CTPackage)
            <-[:CONTAINS_PACKAGE]-(:CTCatalogue {{name: "{settings.sdtm_ct_catalogue_name}"}})"""

            query += "MATCH (study_root)-[study_has_version:HAS_VERSION WHERE study_has_version.end_date IS NULL]->(study_value)"
        else:
            if study_uid is not None:
                query = "MATCH (study_root:StudyRoot {uid:$study_uid})-[study_has_version:HAS_VERSION {status:'RELEASED', version:$study_value_version}]->(study_value:StudyValue)"
            else:
                query = "MATCH (study_root:StudyRoot)-[study_has_version:HAS_VERSION {status:'RELEASED', version:$study_value_version}]->(study_value:StudyValue)"

            query += f"""OPTIONAL MATCH (study_value)-[:HAS_STUDY_STANDARD_VERSION]->(:StudyStandardVersion)-[:HAS_CT_PACKAGE]->(ct_package:CTPackage)
            <-[:CONTAINS_PACKAGE]-(:CTCatalogue {{name: "{settings.sdtm_ct_catalogue_name}"}})"""

        effective_date_clause = """<-[:HAS_TERM_ROOT]-(:CTCodelistTerm)<-[ht:HAS_TERM WHERE (ct_package.effective_date IS NULL AND ht.end_date IS NULL)
        OR (ht.start_date <= datetime(s"{date(ct_package.effective_date)}T23:59:59.999999999Z") < datetime(ht.end_date))
        OR (ht.end_date IS NULL AND (ht.start_date <= datetime(s"{date(ct_package.effective_date)}T23:59:59.999999999Z")))]-(:CTCodelistRoot)"""

        if study_data_supplier_uid is None:
            query += """
            MATCH (study_value)-[:HAS_STUDY_DATA_SUPPLIER]->(study_data_supplier:StudySelection:StudyDataSupplier)
            """
        else:
            query += """
            MATCH (study_value)-[:HAS_STUDY_DATA_SUPPLIER]->(study_data_supplier:StudySelection:StudyDataSupplier {uid: $study_data_supplier_uid})
            """

        query += f"""
            -[:HAS_DATA_SUPPLIER]->(data_supplier_value:DataSupplierValue)
            MATCH (data_supplier_value)-[:HAS_VERSION]-(data_supplier_root:DataSupplierRoot)
            MATCH (study_data_supplier)<-[:AFTER]-(after_study_action:StudyAction)
            OPTIONAL MATCH (study_data_supplier)<-[:BEFORE]-(before_study_action:StudyAction)
            OPTIONAL MATCH (study_data_supplier)-[:HAS_STUDY_DATA_SUPPLIER_TYPE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->(study_data_supplier_type:CTTermRoot)
            {effective_date_clause}
            RETURN DISTINCT
                study_data_supplier.uid AS study_data_supplier_uid,
                study_data_supplier.order AS study_data_supplier_order,
                study_data_supplier.blinded AS blinded,
                data_supplier_root.uid AS data_supplier_uid,
                data_supplier_value.name AS name,
                data_supplier_value.description AS description,
                data_supplier_value.order AS order,
                data_supplier_value.api_base_url AS api_base_url,
                data_supplier_value.ui_base_url AS ui_base_url,
                study_data_supplier_type.uid AS study_data_supplier_type_uid,
                after_study_action.date AS start_date,
                coalesce(after_study_action.author_id, after_study_action.author) AS author_username,
                before_study_action.date AS end_date,
                labels(after_study_action) AS change_type,
                study_root.uid AS study_uid,
                study_has_version.version AS study_version,
                datetime(s"{{date(ct_package.effective_date)}}T23:59:59.999999999Z") AS study_effective_date
            ORDER BY study_data_supplier_order ASC, study_data_supplier_uid ASC
            """

        db_rs = db.cypher_query(
            query,
            params={
                "study_uid": study_uid,
                "study_data_supplier_uid": study_data_supplier_uid,
                "study_value_version": study_value_version,
            },
        )
        return [
            StudyDataSupplierVO.from_repository_row(r) for r in db_result_to_list(db_rs)
        ]

    def retrieve_audit_trail(
        self, study_uid: str, study_data_supplier_uid: str | None = None
    ):
        if study_data_supplier_uid is not None:
            query = f"""
            MATCH (study_root:StudyRoot {{uid: $study_uid}})-[:AUDIT_TRAIL]->(:StudyAction)-[:BEFORE|AFTER]->(study_data_supplier:StudyDataSupplier {{uid: $study_data_supplier_uid}})
            OPTIONAL MATCH (study_root)-->(study_value:StudyValue)-[:HAS_STUDY_STANDARD_VERSION]->(:StudyStandardVersion)-[:HAS_CT_PACKAGE]->(ct_package:CTPackage)
            <-[:CONTAINS_PACKAGE]-(:CTCatalogue {{name: "{settings.sdtm_ct_catalogue_name}"}})
            WITH study_data_supplier, ct_package
            MATCH (study_data_supplier)-[:AFTER|BEFORE*0..]-(all_sds:StudyDataSupplier)
            WITH DISTINCT all_sds, ct_package
            """
        else:
            query = f"""
            MATCH (study_root:StudyRoot {{uid: $study_uid}})-[:AUDIT_TRAIL]->(:StudyAction)-[:BEFORE|AFTER]->(all_sds:StudyDataSupplier)
            OPTIONAL MATCH (study_root)-->(study_value:StudyValue)-[:HAS_STUDY_STANDARD_VERSION]->(:StudyStandardVersion)
            -[:HAS_CT_PACKAGE]->(ct_package:CTPackage)<-[:CONTAINS_PACKAGE]-(:CTCatalogue {{name: "{settings.sdtm_ct_catalogue_name}"}})
            WITH DISTINCT all_sds, ct_package
            """

        query += """
            MATCH (all_sds)-[:HAS_DATA_SUPPLIER]->(data_supplier_value:DataSupplierValue)
            MATCH (data_supplier_value)-[:HAS_VERSION]-(data_supplier_root:DataSupplierRoot)
            MATCH (all_sds)<-[:AFTER]-(after_study_action:StudyAction)
            OPTIONAL MATCH (all_sds)<-[:BEFORE]-(before_study_action:StudyAction)
            OPTIONAL MATCH (all_sds)-[:HAS_STUDY_DATA_SUPPLIER_TYPE]->(:CTTermContext)-[:HAS_SELECTED_TERM]->
            (study_data_supplier_type:CTTermRoot)<-[:HAS_TERM_ROOT]-(:CTCodelistTerm)
            <-[ht:HAS_TERM WHERE (ct_package.effective_date IS NULL AND ht.end_date IS NULL)
            OR (ht.start_date <= datetime(s"{date(ct_package.effective_date)}T23:59:59.999999999Z") < datetime(ht.end_date))
            OR (ht.end_date IS NULL AND (ht.start_date <= datetime(s"{date(ct_package.effective_date)}T23:59:59.999999999Z")))]-(:CTCodelistRoot)
            RETURN DISTINCT
                all_sds.uid AS study_data_supplier_uid,
                all_sds.order AS study_data_supplier_order,
                all_sds.blinded AS blinded,
                data_supplier_root.uid AS data_supplier_uid,
                data_supplier_value.name AS name,
                data_supplier_value.description AS description,
                data_supplier_value.order AS order,
                data_supplier_value.api_base_url AS api_base_url,
                data_supplier_value.ui_base_url AS ui_base_url,
                study_data_supplier_type.uid AS study_data_supplier_type_uid,
                after_study_action.date AS start_date,
                coalesce(after_study_action.author_id, after_study_action.author) AS author_username,
                before_study_action.date AS end_date,
                labels(after_study_action) AS change_type,
                datetime(s"{date(ct_package.effective_date)}T23:59:59.999999999Z") AS study_effective_date
            ORDER BY study_data_supplier_uid DESC, start_date DESC
            """

        db_rs = db.cypher_query(
            query,
            params={
                "study_uid": study_uid,
                "study_data_supplier_uid": study_data_supplier_uid,
            },
        )
        return [
            StudyDataSupplierVO.from_repository_row({**r, "study_uid": study_uid})
            for r in db_result_to_list(db_rs)
        ]
