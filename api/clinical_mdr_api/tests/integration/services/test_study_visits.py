from clinical_mdr_api.domains.study_selections.study_epoch import (
    StudyEpochVO,
    TimelineAR,
)
from clinical_mdr_api.domains.study_selections.study_visit import StudyVisitVO
from clinical_mdr_api.models.study_selections.study_epoch import StudyEpochEditInput
from clinical_mdr_api.models.study_selections.study_visit import (
    StudyVisit,
    StudyVisitEditInput,
)
from clinical_mdr_api.services.studies.study_epoch import StudyEpochService
from clinical_mdr_api.services.studies.study_visit import StudyVisitService
from clinical_mdr_api.tests.integration.utils.method_library import (
    create_visit_with_update,
    preview_visit_with_update,
    update_visit_with_update,
)
from clinical_mdr_api.tests.integration.utils.study_visit_setup import (
    StudyVisitTestCase,
    assert_get_all_visits_lite_compares,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils


class TestStudyVisitManagement(StudyVisitTestCase):
    database_name = "studiesvisitstestt"

    def test__list__visits_studies(self):
        inputs = {
            "study_epoch_uid": self.epoch1.uid,
            "visit_type": {"term_uid": "VisitType_0001"},
            "time_reference": {"term_uid": "VisitSubType_0005"},
            "time_value": 0,
            "time_unit_uid": self.day_uid,
            "is_global_anchor_visit": True,
            "visit_class": "SINGLE_VISIT",
            "visit_subclass": "SINGLE_VISIT",
        }
        preview = preview_visit_with_update(self.study.uid, **inputs)
        print("PREVIEW", preview)
        self.assertEqual(preview.order, 1)
        self.assertEqual(preview.unique_visit_number, 100)
        self.assertEqual(preview.study_duration_weeks_label, "0 weeks")
        self.assertEqual(preview.week_in_study_label, "Week 0")

        create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0001"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=0,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=True,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=12,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        inputs = {
            "study_epoch_uid": self.epoch1.uid,
            "visit_type": {"term_uid": "VisitType_0004"},
            "time_reference": {"term_uid": "VisitSubType_0005"},
            "time_value": 20,
            "time_unit_uid": self.day_uid,
            "is_global_anchor_visit": False,
            "visit_class": "SINGLE_VISIT",
            "visit_subclass": "SINGLE_VISIT",
        }
        preview = preview_visit_with_update(self.study.uid, **inputs)
        print("PREVIEW", preview)
        self.assertEqual(preview.order, 4)
        self.assertEqual(preview.unique_visit_number, 400)
        self.assertEqual(preview.study_duration_weeks_label, "2 weeks")
        self.assertEqual(preview.week_in_study_label, "Week 2")

        version3 = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0004"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=20,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        self.assertEqual(version3.unique_visit_number, preview.unique_visit_number)
        self.assertEqual(version3.study_duration_weeks_label, "2 weeks")
        self.assertEqual(version3.week_in_study_label, "Week 2")
        version4 = create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=30,
            time_unit_uid=self.day_uid,
            visit_sublabel_reference=None,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="ANCHOR_VISIT_IN_GROUP_OF_SUBV",
        )
        version5 = create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0002"},
            time_value=31,
            time_unit_uid=self.day_uid,
            visit_sublabel_reference=version4.uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV",
        )
        visit_service: StudyVisitService = StudyVisitService(study_uid=self.study.uid)
        visits = visit_service.get_all_visits(self.study.uid)
        self.assertEqual(len(visits.items), 6)

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(visits.items, self.study.uid)

        v3new: StudyVisit = visit_service.find_by_uid(
            study_uid=self.study.uid, uid=version3.uid
        )
        self.assertEqual(v3new.order, 4)
        self.assertEqual(v3new.unique_visit_number, 400)

        self.assertEqual(v3new.study_day_number, 21)
        self.assertEqual(v3new.min_visit_window_value, -1)
        self.assertEqual(v3new.max_visit_window_value, 1)

        self.assertEqual(v3new.study_duration_weeks_label, "2 weeks")
        self.assertEqual(v3new.week_in_study_label, "Week 2")

        v5new: StudyVisit = visit_service.find_by_uid(
            study_uid=self.study.uid, uid=version4.uid
        )
        self.assertEqual(v5new.order, 5)
        print("V%sub", v5new)
        self.assertEqual(v5new.unique_visit_number, 500)

        self.assertEqual(v5new.study_duration_weeks_label, "4 weeks")
        self.assertEqual(v5new.week_in_study_label, "Week 4")

        v6new: StudyVisit = visit_service.find_by_uid(
            study_uid=self.study.uid, uid=version5.uid
        )
        self.assertEqual(v6new.order, 6)
        print("V%sub", v6new)
        self.assertEqual(v6new.unique_visit_number, 510)

        references = visit_service.get_all_references(self.study.uid)
        self.assertEqual(len(references), 2)
        visit: StudyVisit = references[0]
        self.assertEqual(visit.visit_type.sponsor_preferred_name, "BASELINE")
        self.assertEqual(visit.study_duration_weeks_label, "0 weeks")
        self.assertEqual(visit.week_in_study_label, "Week 0")

        visit = references[1]
        self.assertEqual(visit.visit_type.sponsor_preferred_name, "BASELINE2")
        self.assertEqual(visit.study_duration_weeks_label, "4 weeks")
        self.assertEqual(visit.week_in_study_label, "Week 4")

        inputs = {
            "study_epoch_uid": self.epoch2.uid,
            "visit_type": {"term_uid": "VisitType_0003"},
            "time_reference": {"term_uid": "VisitSubType_0002"},
            "time_value": 40,
            "time_unit_uid": self.day_uid,
            "visit_sublabel_reference": version4.uid,
            "is_global_anchor_visit": False,
            "visit_class": "SINGLE_VISIT",
            "visit_subclass": "ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV",
        }
        preview = preview_visit_with_update(self.study.uid, **inputs)
        print("PREVIEW", preview)
        self.assertEqual(preview.unique_visit_number, 520)
        self.assertEqual(preview.study_duration_weeks_label, "10 weeks")
        self.assertEqual(preview.week_in_study_label, "Week 10")

        epoch_service: StudyEpochService = StudyEpochService()
        epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(epochs), 3)
        epoch1 = epochs[0]
        epoch2 = epochs[1]
        study_epochs = epoch_service.repo.find_all_epochs_by_study(self.study.uid)

        epoch = epoch_service.find_by_uid(epoch1.uid, study_uid=self.study.uid)
        start_rule = "New start rule"
        end_rule = "New end rule"
        edit_input = StudyEpochEditInput(
            study_uid=epoch.study_uid,
            start_rule=start_rule,
            end_rule=end_rule,
            change_description="rules change",
        )
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )

        visit_repo = epoch_service._repos.study_visit_repository
        study_visits = visit_repo.find_all_visits_by_study_uid(self.study.uid)
        self.assertEqual(len(study_visits), 6)
        timeline = TimelineAR(self.study.uid, _visits=study_visits)
        epochs = timeline.collect_visits_to_epochs(study_epochs)
        visit_vo: StudyVisitVO
        epoch_vo: StudyEpochVO
        for visit_vo in timeline.ordered_study_visits:
            print(
                "VIS",
                visit_vo.uid,
                visit_vo.study_day_number,
                visit_vo.get_unified_window(),
            )
            self.assertEqual(
                visit_vo.get_unified_window(),
                (visit_vo.study_day_number - 1, visit_vo.study_day_number + 1),
            )

        for study_visit in study_visits:
            if study_visit.uid == version3.uid:
                visit3_vo: StudyVisitVO = study_visit
                self.assertEqual(visit3_vo.study_day_number, 21)
                self.assertEqual(visit3_vo.study_week_number, 3)
        for epoch_vo in study_epochs:
            print(
                "EPOCH", epoch_vo.uid, epoch_vo.get_start_day(), epoch_vo.get_end_day()
            )
        print("EPOCH 1", epoch1)
        print("EPOCH 2", epoch2)
        self.assertEqual(epoch1.start_day, 1)
        self.assertEqual(epoch1.end_day, 31)
        self.assertEqual(epoch2.start_day, epoch1.end_day)
        self.assertEqual(epoch2.end_day, 62)

        v3update = update_visit_with_update(
            v3new.uid,
            uid=v3new.uid,
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0004"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=25,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        self.assertEqual(v3update.study_day_number, 26)

    def test__edit_visit_successfully_handled(self):
        visit_service = StudyVisitService(study_uid=self.study.uid)
        visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0001"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=0,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=True,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
            epoch_allocation={"term_uid": "EpochAllocation_0001"},
        )
        self.assertEqual(
            visit.is_soa_milestone,
            False,
        )
        epoch_service: StudyEpochService = StudyEpochService()
        epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(epochs), 3)
        epoch1 = epochs[0]

        epoch = epoch_service.find_by_uid(epoch1.uid, study_uid=self.study.uid)
        start_rule = "New start rule"
        end_rule = "New end rule"
        edit_input = StudyEpochEditInput(
            study_uid=epoch.study_uid,
            start_rule=start_rule,
            end_rule=end_rule,
            change_description="rules change",
        )
        # locking and unlocking to create multiple study value relationships on the existent StudySelections
        TestUtils.lock_and_unlock_study(
            study_uid=self.study.uid,
            reason_for_lock_term_uid=self.reason_for_lock_term_uid,
            reason_for_unlock_term_uid=self.reason_for_unlock_term_uid,
        )

        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )

        edit_input = {
            "uid": visit.uid,
            "study_epoch_uid": visit.study_epoch_uid,
            "visit_type": {"term_uid": "VisitType_0001"},
            "time_reference": {"term_uid": "VisitSubType_0005"},
            "time_value": 7,
            "time_unit_uid": self.day_uid,
            "visit_contact_mode": {"term_uid": "VisitContactMode_0002"},
            "max_visit_window_value": 10,
            "min_visit_window_value": 0,
            "visit_window_unit_uid": visit.visit_window_unit_uid,
            "show_visit": True,
            "is_global_anchor_visit": False,
            "is_soa_milestone": True,
            "visit_class": "SINGLE_VISIT",
            "visit_subclass": "SINGLE_VISIT",
            "epoch_allocation": {"term_uid": "EpochAllocation_0002"},
        }
        visit_service.edit(
            study_uid=visit.study_uid,
            study_visit_uid=visit.uid,
            study_visit_input=StudyVisitEditInput(**edit_input),
        )
        visit_after_update = visit_service.find_by_uid(
            study_uid=self.study.uid, uid=visit.uid
        )
        self.assertEqual(
            visit_after_update.is_soa_milestone,
            True,
        )
        self.assertEqual(
            visit_after_update.visit_contact_mode.term_uid,
            edit_input["visit_contact_mode"]["term_uid"],
        )
        self.assertEqual(
            visit_after_update.max_visit_window_value,
            edit_input["max_visit_window_value"],
        )
        self.assertEqual(
            visit_after_update.min_visit_window_value,
            edit_input["min_visit_window_value"],
        )
        self.assertEqual(visit_after_update.time_unit_uid, edit_input["time_unit_uid"])
        self.assertEqual(visit_after_update.time_value, edit_input["time_value"])
        self.assertEqual(visit_after_update.show_visit, edit_input["show_visit"])
        self.assertEqual(
            visit_after_update.time_reference.term_uid,
            edit_input["time_reference"]["term_uid"],
        )
        self.assertEqual(
            visit_after_update.visit_type.term_uid, edit_input["visit_type"]["term_uid"]
        )
        self.assertEqual(
            visit_after_update.epoch_allocation.term_uid,
            edit_input["epoch_allocation"]["term_uid"],
        )
        self.assertEqual(visit_after_update.study_duration_weeks_label, "1 weeks")
        self.assertEqual(visit_after_update.week_in_study_label, "Week 1")

    def test__version_visits(self):
        visit_service = StudyVisitService(study_uid=self.study.uid)
        first_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0001"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=0,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=True,
            is_soa_milestone=True,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
            epoch_allocation={"term_uid": "EpochAllocation_0001"},
        )
        self.assertEqual(first_visit.is_soa_milestone, True)

        epoch_service: StudyEpochService = StudyEpochService()
        epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(epochs), 3)
        epoch1 = epochs[0]

        epoch = epoch_service.find_by_uid(epoch1.uid, study_uid=self.study.uid)
        start_rule = "New start rule"
        end_rule = "New end rule"
        edit_input = StudyEpochEditInput(
            study_uid=epoch.study_uid,
            start_rule=start_rule,
            end_rule=end_rule,
            change_description="rules change",
        )
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )

        edit_input = {
            "uid": first_visit.uid,
            "study_epoch_uid": first_visit.study_epoch_uid,
            "visit_type": {"term_uid": "VisitType_0001"},
            "time_reference": {"term_uid": "VisitSubType_0005"},
            "time_value": 7,
            "time_unit_uid": self.day_uid,
            "visit_contact_mode": {"term_uid": "VisitContactMode_0002"},
            "max_visit_window_value": 10,
            "min_visit_window_value": 0,
            "visit_window_unit_uid": first_visit.visit_window_unit_uid,
            "show_visit": True,
            "is_global_anchor_visit": False,
            "is_soa_milestone": False,
            "visit_class": "SINGLE_VISIT",
            "visit_subclass": "SINGLE_VISIT",
            "epoch_allocation": {"term_uid": "EpochAllocation_0002"},
        }
        visit_service.edit(
            study_uid=first_visit.study_uid,
            study_visit_uid=first_visit.uid,
            study_visit_input=StudyVisitEditInput(**edit_input),
        )
        visit_after_update = visit_service.find_by_uid(
            study_uid=self.study.uid, uid=first_visit.uid
        )

        self.assertEqual(visit_after_update.is_soa_milestone, False)
        self.assertEqual(
            visit_after_update.visit_contact_mode.term_uid,
            edit_input["visit_contact_mode"]["term_uid"],
        )
        self.assertEqual(
            visit_after_update.max_visit_window_value,
            edit_input["max_visit_window_value"],
        )
        self.assertEqual(
            visit_after_update.min_visit_window_value,
            edit_input["min_visit_window_value"],
        )
        self.assertEqual(visit_after_update.time_unit_uid, edit_input["time_unit_uid"])
        self.assertEqual(visit_after_update.time_value, edit_input["time_value"])
        self.assertEqual(visit_after_update.show_visit, edit_input["show_visit"])
        self.assertEqual(
            visit_after_update.time_reference.term_uid,
            edit_input["time_reference"]["term_uid"],
        )
        self.assertEqual(
            visit_after_update.visit_type.term_uid, edit_input["visit_type"]["term_uid"]
        )
        self.assertEqual(
            visit_after_update.epoch_allocation.term_uid,
            edit_input["epoch_allocation"]["term_uid"],
        )
        self.assertEqual(visit_after_update.study_duration_weeks_label, "1 weeks")
        self.assertEqual(visit_after_update.week_in_study_label, "Week 1")

        # Verify specific StudyVisit audit-trail
        visits_versions = visit_service.audit_trail(
            visit_uid=first_visit.uid,
            study_uid=first_visit.study_uid,
        )
        first_visit_after_edit = visits_versions[0]
        first_visit_after_create = visits_versions[1]
        self.assertEqual(first_visit_after_edit.uid, first_visit.uid)
        self.assertEqual(
            first_visit_after_edit.visit_contact_mode.term_uid,
            edit_input["visit_contact_mode"]["term_uid"],
        )
        self.assertEqual(
            first_visit_after_edit.max_visit_window_value,
            edit_input["max_visit_window_value"],
        )
        self.assertEqual(
            first_visit_after_edit.min_visit_window_value,
            edit_input["min_visit_window_value"],
        )
        self.assertEqual(first_visit_after_edit.time_value, edit_input["time_value"])

        self.assertEqual(
            first_visit_after_edit.epoch_allocation.term_uid,
            edit_input["epoch_allocation"]["term_uid"],
        )
        self.assertGreater(
            first_visit_after_edit.start_date, first_visit_after_create.start_date
        )
        self.assertEqual(first_visit_after_edit.study_duration_weeks_label, "1 weeks")
        self.assertEqual(first_visit_after_edit.week_in_study_label, "Week 1")
        self.assertEqual(first_visit_after_edit.change_type, "Edit")
        self.assertEqual(
            first_visit_after_create.end_date, first_visit_after_edit.start_date
        )
        self.assertEqual(first_visit_after_create.change_type, "Create")
        self.assertEqual(first_visit_after_create.changes, [])
        self.assertEqual(first_visit_after_create.study_duration_weeks_label, "0 weeks")
        self.assertEqual(first_visit_after_create.week_in_study_label, "Week 0")

        time_value = 30
        second_visit = create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=time_value,
            time_unit_uid=self.day_uid,
            visit_sublabel_reference=None,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="ANCHOR_VISIT_IN_GROUP_OF_SUBV",
        )
        # Verify all StudyVisits in a Study audit-trail
        all_visits_versions = visit_service.audit_trail_all_visits(
            study_uid=first_visit.study_uid,
        )

        first_visit_after_edit = all_visits_versions[0]
        first_visit_after_create = all_visits_versions[1]
        second_visit_history = all_visits_versions[2]
        self.assertEqual(first_visit_after_edit.uid, first_visit.uid)
        self.assertEqual(
            first_visit_after_edit.visit_contact_mode.term_uid,
            edit_input["visit_contact_mode"]["term_uid"],
        )
        self.assertEqual(
            first_visit_after_edit.max_visit_window_value,
            edit_input["max_visit_window_value"],
        )
        self.assertEqual(
            first_visit_after_edit.min_visit_window_value,
            edit_input["min_visit_window_value"],
        )
        self.assertEqual(
            first_visit_after_edit.time_unit_uid, edit_input["time_unit_uid"]
        )
        self.assertEqual(first_visit_after_edit.time_value, edit_input["time_value"])
        self.assertEqual(first_visit_after_edit.show_visit, edit_input["show_visit"])
        self.assertEqual(
            first_visit_after_edit.time_reference.term_uid,
            edit_input["time_reference"]["term_uid"],
        )
        self.assertEqual(
            first_visit_after_edit.visit_type.term_uid,
            edit_input["visit_type"]["term_uid"],
        )
        self.assertEqual(
            first_visit_after_edit.epoch_allocation.term_uid,
            edit_input["epoch_allocation"]["term_uid"],
        )
        self.assertEqual(first_visit_after_edit.uid, first_visit_after_create.uid)
        self.assertGreater(
            first_visit_after_edit.start_date, first_visit_after_create.start_date
        )
        self.assertEqual(
            first_visit_after_create.end_date, first_visit_after_edit.start_date
        )
        self.assertEqual(first_visit_after_edit.study_duration_weeks_label, "1 weeks")
        self.assertEqual(first_visit_after_edit.week_in_study_label, "Week 1")
        self.assertEqual(first_visit_after_edit.change_type, "Edit")
        self.assertEqual(first_visit_after_create.change_type, "Create")
        self.assertEqual(first_visit_after_create.changes, [])
        self.assertEqual(first_visit_after_create.study_duration_weeks_label, "0 weeks")
        self.assertEqual(first_visit_after_create.week_in_study_label, "Week 0")
        self.assertEqual(second_visit_history.changes, [])
        self.assertEqual(second_visit_history.uid, second_visit.uid)

    def test__epochs_durations_are_calculated_properly_when_having_empty_epoch(self):
        epoch_service = StudyEpochService()

        create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0001"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=0,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=True,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch3.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch3.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=30,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(epochs), 3)
        epoch3 = epochs[2]

        epoch = epoch_service.find_by_uid(epoch3.uid, study_uid=self.study.uid)
        start_rule = "New start rule"
        end_rule = "New end rule"
        edit_input = StudyEpochEditInput(
            study_uid=epoch.study_uid,
            start_rule=start_rule,
            end_rule=end_rule,
            change_description="rules change",
        )
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )

        study_epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(study_epochs), 3)
        self.assertEqual(study_epochs[0].start_day, 1)
        self.assertEqual(study_epochs[0].duration, 0)
        self.assertEqual(study_epochs[0].end_day, 1)
        self.assertEqual(study_epochs[1].start_day, 1)
        self.assertEqual(study_epochs[1].duration, 10)
        self.assertEqual(study_epochs[1].end_day, 11)
        self.assertEqual(study_epochs[2].start_day, 11)
        self.assertEqual(study_epochs[2].duration, 20)
        self.assertEqual(study_epochs[2].end_day, 31)

    def test__epochs_durations_are_calculated_properly_when_having_last_epoch_with_one_visit(
        self,
    ):
        epoch_service = StudyEpochService()

        create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0001"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=0,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=30,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=40,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        create_visit_with_update(
            study_epoch_uid=self.epoch3.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0001"},
            time_value=50,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(epochs), 3)
        epoch1 = epochs[0]
        epoch2 = epochs[1]
        epoch3 = epochs[2]
        epoch = epoch_service.find_by_uid(epoch1.uid, study_uid=self.study.uid)
        start_rule = "New start rule"
        end_rule = "New end rule"
        edit_input = StudyEpochEditInput(
            study_uid=epoch.study_uid,
            start_rule=start_rule,
            end_rule=end_rule,
            change_description="rules change",
        )
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )
        epoch = epoch_service.find_by_uid(epoch2.uid, study_uid=self.study.uid)
        start_rule = "New start rule"
        end_rule = "New end rule"
        edit_input = StudyEpochEditInput(
            study_uid=epoch.study_uid,
            start_rule=start_rule,
            end_rule=end_rule,
            change_description="rules change",
        )
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )
        epoch = epoch_service.find_by_uid(epoch3.uid, study_uid=self.study.uid)
        start_rule = "New start rule"
        end_rule = "New end rule"
        edit_input = StudyEpochEditInput(
            study_uid=epoch.study_uid,
            start_rule=start_rule,
            end_rule=end_rule,
            change_description="rules change",
        )
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )
        study_epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(study_epochs), 3)
        self.assertEqual(study_epochs[0].start_day, 1)
        self.assertEqual(study_epochs[0].duration, 30)
        self.assertEqual(study_epochs[0].end_day, 31)
        self.assertEqual(study_epochs[1].start_day, 31)
        self.assertEqual(study_epochs[1].duration, 20)
        self.assertEqual(study_epochs[1].end_day, 51)
        self.assertEqual(study_epochs[2].start_day, 51)
        self.assertEqual(study_epochs[2].duration, 7)
        self.assertEqual(study_epochs[2].end_day, 58)
