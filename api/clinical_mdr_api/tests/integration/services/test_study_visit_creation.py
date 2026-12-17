from clinical_mdr_api.models.study_selections.study_epoch import StudyEpochEditInput
from clinical_mdr_api.models.study_selections.study_visit import (
    StudyVisitCreateInput,
    StudyVisitEditInput,
)
from clinical_mdr_api.services.studies.study_epoch import StudyEpochService
from clinical_mdr_api.services.studies.study_visit import StudyVisitService
from clinical_mdr_api.tests.integration.utils.method_library import (
    create_visit_with_update,
)
from clinical_mdr_api.tests.integration.utils.study_visit_setup import (
    StudyVisitTestCase,
    assert_get_all_visits_lite_compares,
)
from common.config import settings
from common.exceptions import NotFoundException, ValidationException
from common.utils import VisitClass


class TestStudyVisitCreation(StudyVisitTestCase):
    database_name = "studyvisitcreationtest"

    def test__create__props_are_correctly_saved(self):
        visit_service = StudyVisitService(study_uid=self.study.uid)

        input_values = {
            "study_epoch_uid": self.epoch1.uid,
            "visit_type": {"term_uid": "VisitType_0001"},
            "time_reference": {"term_uid": "VisitSubType_0001"},
            "time_value": 0,
            "time_unit_uid": self.day_uid,
            "visit_contact_mode": {"term_uid": "VisitContactMode_0002"},
            "max_visit_window_value": 10,
            "min_visit_window_value": 0,
            "show_visit": True,
            "is_global_anchor_visit": False,
            "visit_class": "SINGLE_VISIT",
            "visit_subclass": "SINGLE_VISIT",
            "epoch_allocation": {"term_uid": "EpochAllocation_0002"},
        }
        visit = create_visit_with_update(**input_values)
        visit_after_create = visit_service.find_by_uid(
            study_uid=self.study.uid, uid=visit.uid
        )
        self.assertEqual(
            visit_after_create.visit_contact_mode.term_uid,
            input_values["visit_contact_mode"]["term_uid"],
        )
        self.assertEqual(
            visit_after_create.max_visit_window_value,
            input_values["max_visit_window_value"],
        )
        self.assertEqual(
            visit_after_create.min_visit_window_value,
            input_values["min_visit_window_value"],
        )
        self.assertEqual(
            visit_after_create.time_unit_uid, input_values["time_unit_uid"]
        )
        self.assertEqual(visit_after_create.time_value, input_values["time_value"])
        self.assertEqual(visit_after_create.show_visit, input_values["show_visit"])
        self.assertEqual(
            visit_after_create.time_reference.term_uid,
            input_values["time_reference"]["term_uid"],
        )
        self.assertEqual(
            visit_after_create.visit_type.term_uid,
            input_values["visit_type"]["term_uid"],
        )
        self.assertEqual(
            visit_after_create.epoch_allocation.term_uid,
            input_values["epoch_allocation"]["term_uid"],
        )
        self.assertEqual(visit_after_create.study_duration_weeks_label, "0 weeks")
        self.assertEqual(visit_after_create.week_in_study_label, "Week 0")

    def test__create_subvisits_uvn__reordered_successfully(self):
        visit_service = StudyVisitService(study_uid=self.study.uid)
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
        time_value = 30
        first_visit_in_seq_of_subvisits = create_visit_with_update(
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
        sub_visit_uvn = 200
        # we add so many subvists as there is a logic of
        # recalculating subvists unique-visit-numbers when we exceed allowed limits
        for i in range(1, 21):
            all_visits = None
            create_visit_with_update(
                study_epoch_uid=self.epoch2.uid,
                visit_type={"term_uid": "VisitType_0003"},
                time_reference={"term_uid": "VisitSubType_0005"},
                time_value=time_value + i,
                time_unit_uid=self.day_uid,
                visit_sublabel_reference=first_visit_in_seq_of_subvisits.uid,
                is_global_anchor_visit=False,
                visit_class="SINGLE_VISIT",
                visit_subclass="ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV",
            )
            # check unique visit numbers before recalculation
            if i == 9:
                all_visits = visit_service.get_all_visits(
                    study_uid=self.study.uid
                ).items
                for sub_idx, sub_visit in enumerate(all_visits[1:]):
                    if (
                        sub_visit.visit_subclass
                        == "ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV"
                    ):
                        self.assertEqual(
                            sub_visit.study_day_number - 1,
                            time_value + time_value + sub_idx,
                        )
                    self.assertEqual(
                        sub_visit.unique_visit_number, sub_visit_uvn + sub_idx * 10
                    )
            # check unique visit numbers after first recalculation
            if i == 10:
                all_visits = visit_service.get_all_visits(
                    study_uid=self.study.uid
                ).items
                for sub_idx, sub_visit in enumerate(all_visits[1:]):
                    if (
                        sub_visit.visit_subclass
                        == "ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV"
                    ):
                        self.assertEqual(
                            sub_visit.study_day_number - 1,
                            time_value + time_value + sub_idx,
                        )
                    self.assertEqual(
                        sub_visit.unique_visit_number, sub_visit_uvn + sub_idx * 5
                    )
            # check unique visit numbers after second recalculation
            if i == 20:
                all_visits = visit_service.get_all_visits(
                    study_uid=self.study.uid
                ).items
                for sub_idx, sub_visit in enumerate(all_visits[1:]):
                    if (
                        sub_visit.visit_subclass
                        == "ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV"
                    ):
                        self.assertEqual(
                            sub_visit.study_day_number - 1,
                            time_value + time_value + sub_idx,
                        )
                    self.assertEqual(
                        sub_visit.unique_visit_number, sub_visit_uvn + sub_idx * 1
                    )

            # check lite version of get_all_visits returns the same visits as normal version
            if all_visits:
                assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=-1,
            time_unit_uid=self.day_uid,
            visit_sublabel_reference=first_visit_in_seq_of_subvisits.uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV",
        )
        epoch_service: StudyEpochService = StudyEpochService()
        epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(epochs), 3)
        epoch2 = epochs[1]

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

        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items
        self.assertEqual(len(all_visits), 23)

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        all_visits = [
            visit
            for visit in all_visits
            if visit.unique_visit_number is not None
            and sub_visit_uvn <= visit.unique_visit_number < sub_visit_uvn + 100
        ]

        self.assertEqual(all_visits[0].unique_visit_number, sub_visit_uvn)
        self.assertEqual(all_visits[0].study_day_number - 1, time_value - 1)
        self.assertEqual(all_visits[1].unique_visit_number, sub_visit_uvn + 1)
        self.assertEqual(all_visits[1].study_day_number - 1, time_value)

    def test__get_global_anchor_visit(self):
        visit_service = StudyVisitService(study_uid=self.study.uid)

        with self.assertRaises(NotFoundException):
            visit_service.get_global_anchor_visit(study_uid=self.study.uid)

        vis = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0001"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=0,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=True,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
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
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )
        global_anchor_visit = visit_service.get_global_anchor_visit(
            study_uid=self.study.uid
        )
        self.assertEqual(global_anchor_visit.uid, vis.uid)
        self.assertEqual(global_anchor_visit.visit_name, vis.visit_name)
        self.assertEqual(
            global_anchor_visit.visit_type_name,
            vis.visit_type.sponsor_preferred_name,
        )

    def test__get_anchor_visits_in_a_group_of_subvisits(self):
        visit_service = StudyVisitService(study_uid=self.study.uid)

        anchor_visits = visit_service.get_anchor_visits_in_a_group_of_subvisits(
            study_uid=self.study.uid
        )
        self.assertEqual(anchor_visits, [])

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
        anchor_visit = create_visit_with_update(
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
        epoch_service: StudyEpochService = StudyEpochService()
        epochs = epoch_service.get_all_epochs(self.study.uid).items
        self.assertEqual(len(epochs), 3)
        epoch2 = epochs[1]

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
        anchor_visits = visit_service.get_anchor_visits_in_a_group_of_subvisits(
            study_uid=self.study.uid
        )
        self.assertEqual(len(anchor_visits), 1)
        self.assertEqual(anchor_visit.uid, anchor_visits[0].uid)
        self.assertEqual(anchor_visit.visit_name, anchor_visits[0].visit_name)
        self.assertEqual(
            anchor_visit.visit_type.sponsor_preferred_name,
            anchor_visits[0].visit_type_name,
        )

    def test__create_visit_with_duplicated_timing__error_raised(self):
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
        with self.assertRaises(ValidationException):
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

    def test__create_unscheduled_visit_without_time_data__no_error_is_raised(self):
        visit_service: StudyVisitService = StudyVisitService(study_uid=self.study.uid)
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
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        non_visit_input = {
            "study_epoch_uid": self.epoch1.uid,
            "consecutive_visit_group": None,
            "show_visit": True,
            "description": "description",
            "end_rule": "end_rule",
            "visit_contact_mode": {"term_uid": "VisitContactMode_0001"},
            "visit_type": {"term_uid": "VisitType_0003"},
            "is_global_anchor_visit": False,
            "visit_class": "NON_VISIT",
        }
        visit_input = StudyVisitCreateInput(**non_visit_input)
        non_visit = visit_service.create(
            study_uid=self.study.uid, study_visit_input=visit_input
        )
        # When no start_rule is provided, it should default to settings value
        self.assertEqual(non_visit.start_rule, settings.non_visit_start_rule)
        # visit_name is derived from the Non-visit number
        self.assertEqual(non_visit.visit_name, f"Visit {settings.non_visit_number}")
        with self.assertRaises(ValidationException):
            visit_service.create(
                study_uid=self.study.uid, study_visit_input=visit_input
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
        epoch_service.edit(
            study_uid=epoch.study_uid,
            study_epoch_uid=epoch.uid,
            study_epoch_input=edit_input,
        )

        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items

        self.assertEqual(len(all_visits), 3)
        self.assertEqual(all_visits[0].time_value, 0)
        self.assertEqual(all_visits[1].time_value, 10)
        self.assertIsNone(all_visits[2].time_value)
        self.assertIsNone(all_visits[2].time_reference)
        self.assertIsNone(all_visits[2].time_reference)
        self.assertEqual(all_visits[2].unique_visit_number, settings.non_visit_number)
        self.assertEqual(
            all_visits[2].visit_short_name, f"V{settings.non_visit_number}"
        )
        self.assertEqual(all_visits[2].min_visit_window_value, -9999)
        self.assertEqual(all_visits[2].max_visit_window_value, 9999)

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        unscheduled_visit_input = {
            "study_epoch_uid": self.epoch1.uid,
            "consecutive_visit_group": None,
            "show_visit": True,
            "description": "description",
            "end_rule": "end_rule",
            "visit_contact_mode": {"term_uid": "VisitContactMode_0001"},
            "visit_type": {"term_uid": "VisitType_0003"},
            "is_global_anchor_visit": False,
            "visit_class": "UNSCHEDULED_VISIT",
        }
        visit_input = StudyVisitCreateInput(**unscheduled_visit_input)
        unscheduled_visit = visit_service.create(
            study_uid=self.study.uid, study_visit_input=visit_input
        )
        # When no start_rule is provided, it should default to settings value
        self.assertEqual(
            unscheduled_visit.start_rule,
            settings.unscheduled_visit_start_rule,
        )
        # visit_name is derived from the Unscheduled visit number
        self.assertEqual(
            unscheduled_visit.visit_name,
            f"Visit {settings.unscheduled_visit_number}",
        )
        with self.assertRaises(ValidationException) as message:
            non_visit_input.update({"uid": unscheduled_visit.uid})
            edit_input = StudyVisitEditInput(**non_visit_input)
            visit_service.edit(
                study_uid=self.study.uid,
                study_visit_uid=unscheduled_visit.uid,
                study_visit_input=edit_input,
            )
        self.assertEqual(
            f"There is already a Visit 29999 in the Study {self.study.uid}",
            message.exception.msg,
        )

        custom_start_rule = "Custom unscheduled start rule"
        updated_description = "Updated description"
        unscheduled_visit_input.update(
            {
                "uid": unscheduled_visit.uid,
                "description": updated_description,
                "start_rule": custom_start_rule,
            }
        )
        edited_unscheduled_visit = visit_service.edit(
            study_uid=self.study.uid,
            study_visit_uid=unscheduled_visit.uid,
            study_visit_input=StudyVisitEditInput(**unscheduled_visit_input),
        )
        assert edited_unscheduled_visit.description == updated_description
        # When start_rule is provided, it should use the provided value
        self.assertEqual(
            edited_unscheduled_visit.start_rule,
            custom_start_rule,
        )

        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items
        unscheduled = next(
            v for v in all_visits if v.visit_class == VisitClass.UNSCHEDULED_VISIT
        )
        self.assertEqual(
            unscheduled.visit_short_name, f"V{settings.unscheduled_visit_number}"
        )
