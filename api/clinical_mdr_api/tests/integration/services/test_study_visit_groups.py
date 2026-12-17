from clinical_mdr_api.domains.study_selections.study_visit import VisitGroupFormat
from clinical_mdr_api.models.study_selections.study_epoch import StudyEpochEditInput
from clinical_mdr_api.models.study_selections.study_visit import StudyVisitEditInput
from clinical_mdr_api.services.studies.study_activity_schedule import (
    StudyActivityScheduleService,
)
from clinical_mdr_api.services.studies.study_epoch import StudyEpochService
from clinical_mdr_api.services.studies.study_visit import StudyVisitService
from clinical_mdr_api.tests.integration.utils.factory_activity import (
    create_study_activity,
)
from clinical_mdr_api.tests.integration.utils.factory_visit import (
    generate_default_input_data_for_visit,
)
from clinical_mdr_api.tests.integration.utils.method_library import (
    create_visit_with_update,
)
from clinical_mdr_api.tests.integration.utils.study_visit_setup import (
    StudyVisitTestCase,
    assert_get_all_visits_lite_compares,
)
from clinical_mdr_api.tests.integration.utils.utils import TestUtils
from common.exceptions import (
    BusinessLogicException,
    ValidationException,
    VisitsAreNotEqualException,
)


class TestStudyVisitGroups(StudyVisitTestCase):
    database_name = "studyvisitgroupstest"

    def test__visit_group_in_list_format(self):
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
        second_vis = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        third_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=15,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        fourth_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=20,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[third_visit.uid, fourth_visit.uid],
            overwrite_visit_from_template=None,
            group_format=VisitGroupFormat.LIST,
        )
        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        consecutive_visit_group = (
            f"{third_visit.visit_short_name},{fourth_visit.visit_short_name}"
        )
        self.assertEqual(len(all_visits), 4)
        self.assertIsNone(all_visits[0].consecutive_visit_group_uid)
        self.assertIsNone(all_visits[1].consecutive_visit_group_uid)
        self.assertEqual(all_visits[2].consecutive_visit_group, consecutive_visit_group)
        self.assertEqual(all_visits[3].consecutive_visit_group, consecutive_visit_group)

        # The call to create visit in the middle of V3,V4 group should succeed as the group is grouped in the LIST format
        visit_after_third_and_before_fourth = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=17,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        self.assertIsNotNone(visit_after_third_and_before_fourth.uid)

        visit_service.delete(study_uid=self.study.uid, study_visit_uid=second_vis.uid)
        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items
        self.assertEqual(len(all_visits), 4)

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        # There was another visit created in between V1 and V3, so the new group name should be 'V1,V3'
        updated_consecutive_group_name = (
            f"{all_visits[1].visit_short_name},{all_visits[3].visit_short_name}"
        )
        self.assertIsNone(all_visits[0].consecutive_visit_group_uid)
        self.assertEqual(
            all_visits[1].consecutive_visit_group, updated_consecutive_group_name
        )
        self.assertIsNone(all_visits[2].consecutive_visit_group_uid)
        self.assertEqual(all_visits[2].uid, visit_after_third_and_before_fourth.uid)
        self.assertEqual(
            all_visits[3].consecutive_visit_group, updated_consecutive_group_name
        )

    def test__group_subsequent_visits_in_consecutive_group(self):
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
        second_vis = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        third_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=15,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        fourth_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=20,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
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
        consecutive_visit_group = (
            f"{second_vis.visit_short_name}-{third_visit.visit_short_name}"
        )
        with self.assertRaises(BusinessLogicException) as message:
            visit_service.assign_visit_consecutive_group(
                study_uid=self.study.uid,
                visits_to_assign=[second_vis.uid, fourth_visit.uid],
                overwrite_visit_from_template=None,
            )
        self.assertEqual(
            "To create visits group please select consecutive visits.",
            message.exception.msg,
        )

        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[second_vis.uid, third_visit.uid],
            overwrite_visit_from_template=None,
        )
        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items
        self.assertEqual(len(all_visits), 4)
        self.assertEqual(all_visits[1].consecutive_visit_group, consecutive_visit_group)
        self.assertEqual(all_visits[2].consecutive_visit_group, consecutive_visit_group)

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        # It shouldn't be possible to create a visit in the middle of a consecutive visit group which is grouped in the RANGE format
        with self.assertRaises(ValidationException) as message:
            visit_input = generate_default_input_data_for_visit()
            visit_input.update(time_value=12, time_unit_uid=self.day_uid)
            TestUtils.create_study_visit(
                study_uid=self.study.uid, study_epoch_uid=self.epoch1.uid, **visit_input
            )
        self.assertEqual(
            f"The visit can't be placed in the middle of Visit Group '{consecutive_visit_group}' which is grouped in the Range way. Uncollapse the '{consecutive_visit_group}' Visit Group first.",
            message.exception.msg,
        )

        with self.assertRaises(BusinessLogicException) as message:
            edit_input = {
                "uid": third_visit.uid,
                "study_epoch_uid": third_visit.study_epoch_uid,
                "time_reference": {"term_uid": third_visit.time_reference.term_uid},
                "time_value": 18,
                "visit_type": {"term_uid": third_visit.visit_type.term_uid},
                "visit_contact_mode": {"term_uid": "VisitContactMode_0001"},
                "time_unit_uid": third_visit.time_unit_uid,
                "is_global_anchor_visit": third_visit.is_global_anchor_visit,
                "visit_class": third_visit.visit_class,
                "show_visit": third_visit.show_visit,
            }
            visit_service.edit(
                study_uid=third_visit.study_uid,
                study_visit_uid=third_visit.uid,
                study_visit_input=StudyVisitEditInput(**edit_input),
            )
        self.assertEqual(
            f"The study visit can't be edited as it is part of visit group {consecutive_visit_group}. The visit group should be uncollapsed first.",
            message.exception.msg,
        )

    def test__group_visits_in_consecutive_group__visits_are_not_equal(self):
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
        second_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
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
        # assign some study activity schedule
        activity_group = TestUtils.create_activity_group(name="activity_group")
        activity_subgroup = TestUtils.create_activity_subgroup(name="activity_subgroup")
        ar1 = TestUtils.create_activity(
            name="ar1",
            library_name="Sponsor",
            activity_groups=[activity_group.uid],
            activity_subgroups=[activity_subgroup.uid],
        )
        ar2 = TestUtils.create_activity(
            name="ar2",
            library_name="Sponsor",
            activity_groups=[activity_group.uid],
            activity_subgroups=[activity_subgroup.uid],
        )
        ar3 = TestUtils.create_activity(
            name="ar3",
            library_name="Sponsor",
            activity_groups=[activity_group.uid],
            activity_subgroups=[activity_subgroup.uid],
        )
        sa1 = create_study_activity(
            study_uid=self.study.uid,
            activity_uid=ar1.uid,
            activity_subgroup_uid=activity_subgroup.uid,
            activity_group_uid=activity_group.uid,
            soa_group_term_uid=self.flowchart_group.term_uid,
        )
        sas1 = TestUtils.create_study_activity_schedule(
            study_uid=self.study.uid,
            study_activity_uid=sa1.study_activity_uid,
            study_visit_uid=second_visit.uid,
        )
        # get all study activity schedules for second visit
        schedule_service = StudyActivityScheduleService()
        sec_vis_all_schedules = schedule_service.get_all_schedules(
            study_uid=self.study.uid, study_visit_uid=second_visit.uid
        )
        self.assertEqual(len(sec_vis_all_schedules), 1)
        self.assertEqual(
            sas1.study_activity_schedule_uid,
            sec_vis_all_schedules[0].study_activity_schedule_uid,
        )

        third_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0003"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=15,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
            visit_contact_mode={"term_uid": "VisitContactMode_0002"},
            max_visit_window_value=10,
            min_visit_window_value=-10,
        )
        epoch_service = StudyEpochService()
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
        sa2 = create_study_activity(
            study_uid=self.study.uid,
            activity_uid=ar2.uid,
            activity_subgroup_uid=activity_subgroup.uid,
            activity_group_uid=activity_group.uid,
            soa_group_term_uid=self.flowchart_group.term_uid,
        )
        sas2 = TestUtils.create_study_activity_schedule(
            study_uid=self.study.uid,
            study_activity_uid=sa2.study_activity_uid,
            study_visit_uid=third_visit.uid,
        )
        sa3 = create_study_activity(
            study_uid=self.study.uid,
            activity_uid=ar3.uid,
            activity_subgroup_uid=activity_subgroup.uid,
            activity_group_uid=activity_group.uid,
            soa_group_term_uid=self.flowchart_group.term_uid,
        )
        sas3 = TestUtils.create_study_activity_schedule(
            study_uid=self.study.uid,
            study_activity_uid=sa3.study_activity_uid,
            study_visit_uid=third_visit.uid,
        )

        # get all study activity schedules for third visit
        third_vis_all_schedules = schedule_service.get_all_schedules(
            study_uid=self.study.uid, study_visit_uid=third_visit.uid
        )
        self.assertEqual(len(third_vis_all_schedules), 2)
        self.assertEqual(
            sas2.study_activity_schedule_uid,
            third_vis_all_schedules[0].study_activity_schedule_uid,
        )
        self.assertEqual(
            sas3.study_activity_schedule_uid,
            third_vis_all_schedules[1].study_activity_schedule_uid,
        )
        # BusinessLogicException is raised as StudyVisits have different:
        # VisitType, VisitContactMode, VisitWindowMin/Max values
        with self.assertRaises(BusinessLogicException) as message:
            visit_service.assign_visit_consecutive_group(
                study_uid=self.study.uid,
                visits_to_assign=[second_visit.uid, third_visit.uid],
                overwrite_visit_from_template=None,
            )
        different_properties = [
            "visit_type",
            "visit_contact_mode",
            "min_visit_window_value",
            "max_visit_window_value",
        ]
        self.assertEqual(
            f"Visit '{second_visit.visit_short_name}' and '{third_visit.visit_short_name}' have the following properties different {different_properties!s}",
            message.exception.msg,
        )

        edit_input = {
            "uid": third_visit.uid,
            "study_epoch_uid": third_visit.study_epoch_uid,
            "visit_type": {"term_uid": "VisitType_0002"},
            "visit_contact_mode": {"term_uid": "VisitContactMode_0001"},
            "max_visit_window_value": 1,
            "min_visit_window_value": -1,
            "time_reference": {"term_uid": third_visit.time_reference.term_uid},
            "time_value": third_visit.time_value,
            "time_unit_uid": third_visit.time_unit_uid,
            "is_global_anchor_visit": third_visit.is_global_anchor_visit,
            "visit_class": third_visit.visit_class,
            "visit_subclass": third_visit.visit_subclass,
            "show_visit": third_visit.show_visit,
        }
        visit_service.edit(
            study_uid=third_visit.study_uid,
            study_visit_uid=third_visit.uid,
            study_visit_input=StudyVisitEditInput(**edit_input),
        )

        # VisitsAreNotEqual is raised as StudyVisits have same properties but diffent schedules assigned
        with self.assertRaises(VisitsAreNotEqualException) as message:
            visit_service.assign_visit_consecutive_group(
                study_uid=self.study.uid,
                visits_to_assign=[second_visit.uid, third_visit.uid],
                overwrite_visit_from_template=None,
            )
        self.assertEqual(
            f"Visit with Name '{second_visit.visit_name}' has different schedules assigned than {third_visit.visit_name}",
            message.exception.msg,
        )
        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[second_visit.uid, third_visit.uid],
            overwrite_visit_from_template=third_visit.uid,
        )
        sec_vis_all_schedules = schedule_service.get_all_schedules(
            study_uid=self.study.uid, study_visit_uid=second_visit.uid
        )
        self.assertEqual(len(sec_vis_all_schedules), 2)
        self.assertEqual(
            sas2.study_activity_uid,
            sec_vis_all_schedules[0].study_activity_uid,
        )
        self.assertEqual(
            sas3.study_activity_uid,
            sec_vis_all_schedules[1].study_activity_uid,
        )
        # the third visit activities should be overwritten from the second study
        third_vis_all_schedules = schedule_service.get_all_schedules(
            study_uid=self.study.uid, study_visit_uid=third_visit.uid
        )
        self.assertEqual(len(third_vis_all_schedules), 2)
        self.assertEqual(
            sas2.study_activity_uid,
            third_vis_all_schedules[0].study_activity_uid,
        )
        self.assertEqual(
            sas3.study_activity_uid,
            third_vis_all_schedules[1].study_activity_uid,
        )
        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items

        self.assertEqual(len(all_visits), 3)
        self.assertEqual(
            all_visits[2].consecutive_visit_group, all_visits[1].consecutive_visit_group
        )
        self.assertEqual(
            all_visits[2].min_visit_window_value, all_visits[1].min_visit_window_value
        )
        self.assertEqual(
            all_visits[2].max_visit_window_value, all_visits[1].max_visit_window_value
        )
        self.assertEqual(
            all_visits[2].visit_contact_mode.term_uid,
            all_visits[1].visit_contact_mode.term_uid,
        )
        self.assertEqual(
            all_visits[2].visit_contact_mode.sponsor_preferred_name,
            all_visits[1].visit_contact_mode.sponsor_preferred_name,
        )

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

    def test__group_visits_in_consecutive_group__visits_are_already_in_consecutive_groups(
        self,
    ):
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
        second_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        third_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=11,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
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
        cons_visit_group = (
            f"{second_visit.visit_short_name}-{third_visit.visit_short_name}"
        )
        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[second_visit.uid, third_visit.uid],
            overwrite_visit_from_template=None,
        )

        second_vis = visit_service.find_by_uid(
            study_uid=self.study.uid, uid=second_visit.uid
        )
        self.assertEqual(second_vis.consecutive_visit_group, cons_visit_group)

        fourth_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=15,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )

        with self.assertRaises(BusinessLogicException) as message:
            visit_service.assign_visit_consecutive_group(
                study_uid=self.study.uid,
                visits_to_assign=[second_visit.uid, third_visit.uid, fourth_visit.uid],
                overwrite_visit_from_template=None,
            )
        self.assertEqual(
            f"Visit with UID '{second_visit.uid}' already has consecutive group {cons_visit_group}",
            message.exception.msg,
        )

        all_available_consecutive_groups = visit_service.get_consecutive_groups(
            study_uid=self.study.uid
        )
        self.assertEqual(len(all_available_consecutive_groups), 1)
        self.assertEqual(
            all_available_consecutive_groups[0].group_name, cons_visit_group
        )

        visit_service.remove_visit_consecutive_group(
            study_uid=self.study.uid,
            consecutive_visit_group_uid=second_visit.consecutive_visit_group_uid,
        )

        consecutive_visit_group = (
            f"{second_visit.visit_short_name}-{fourth_visit.visit_short_name}"
        )
        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[second_visit.uid, third_visit.uid, fourth_visit.uid],
            overwrite_visit_from_template=third_visit.uid,
        )
        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items

        self.assertEqual(len(all_visits), 4)
        self.assertEqual(
            all_visits[3].consecutive_visit_group, all_visits[1].consecutive_visit_group
        )

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        all_available_consecutive_groups = visit_service.get_consecutive_groups(
            study_uid=self.study.uid
        )
        self.assertEqual(len(all_available_consecutive_groups), 1)
        self.assertEqual(
            all_available_consecutive_groups[0].group_name, consecutive_visit_group
        )

    def test__visit_groups_can_be_but_not_have_to_be_subsequent(
        self,
    ):
        visit_service: StudyVisitService = StudyVisitService(study_uid=self.study.uid)
        first_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0001"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=0,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=True,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        second_visit = create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        third_visit = create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=11,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="ANCHOR_VISIT_IN_GROUP_OF_SUBV",
        )
        first_subv = create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=12,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_sublabel_reference=third_visit.uid,
            visit_class="SINGLE_VISIT",
            visit_subclass="ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV",
        )
        second_subv = create_visit_with_update(
            study_epoch_uid=self.epoch2.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=13,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_sublabel_reference=third_visit.uid,
            visit_class="SINGLE_VISIT",
            visit_subclass="ADDITIONAL_SUBVISIT_IN_A_GROUP_OF_SUBV",
        )

        with self.assertRaises(BusinessLogicException) as message:
            visit_service.assign_visit_consecutive_group(
                study_uid=self.study.uid,
                visits_to_assign=[first_visit.uid, second_visit.uid],
                overwrite_visit_from_template=None,
            )
        epoch_names = sorted(
            [
                first_visit.study_epoch.sponsor_preferred_name,
                second_visit.study_epoch.sponsor_preferred_name,
            ]
        )
        self.assertEqual(
            f"Given Visits can't be collapsed as they exist in different Epochs {epoch_names}",
            message.exception.msg,
        )

        with self.assertRaises(BusinessLogicException) as message:
            visit_service.assign_visit_consecutive_group(
                study_uid=self.study.uid,
                visits_to_assign=[second_visit.uid, second_subv.uid],
                overwrite_visit_from_template=None,
            )
        self.assertEqual(
            "To create visits group please select consecutive visits.",
            message.exception.msg,
        )

        # It is possible to group non-consecutive visits if they are in the same epoch and grouped in the LIST format
        grouped_visits = visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[second_visit.uid, second_subv.uid],
            overwrite_visit_from_template=None,
            group_format=VisitGroupFormat.LIST,
        )
        visit_service.remove_visit_consecutive_group(
            study_uid=self.study.uid,
            consecutive_visit_group_uid=grouped_visits[0].consecutive_visit_group_uid,
        )

        first_consecutive_visit_group = (
            f"{second_visit.visit_short_name}-{third_visit.visit_short_name}"
        )
        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[second_visit.uid, third_visit.uid],
            overwrite_visit_from_template=None,
        )

        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items
        self.assertEqual(len(all_visits), 5)
        self.assertEqual(
            all_visits[1].consecutive_visit_group, all_visits[2].consecutive_visit_group
        )

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        all_available_consecutive_groups = visit_service.get_consecutive_groups(
            study_uid=self.study.uid
        )
        self.assertEqual(len(all_available_consecutive_groups), 1)
        self.assertEqual(
            all_available_consecutive_groups[0].group_name,
            first_consecutive_visit_group,
        )

        second_consecutive_visit_group = (
            f"{first_subv.visit_short_name}-{second_subv.visit_short_name}"
        )
        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[first_subv.uid, second_subv.uid],
            overwrite_visit_from_template=None,
        )

        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items
        self.assertEqual(len(all_visits), 5)
        self.assertEqual(
            all_visits[3].consecutive_visit_group, all_visits[4].consecutive_visit_group
        )

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        all_available_consecutive_groups = visit_service.get_consecutive_groups(
            study_uid=self.study.uid
        )
        self.assertEqual(len(all_available_consecutive_groups), 2)
        self.assertEqual(
            all_available_consecutive_groups[0].group_name,
            first_consecutive_visit_group,
        )
        self.assertEqual(
            all_available_consecutive_groups[1].group_name,
            second_consecutive_visit_group,
        )

    def test__remove_consecutive_visit_group(self):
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
        second_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=10,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
            visit_class="SINGLE_VISIT",
            visit_subclass="SINGLE_VISIT",
        )
        third_visit = create_visit_with_update(
            study_epoch_uid=self.epoch1.uid,
            visit_type={"term_uid": "VisitType_0002"},
            time_reference={"term_uid": "VisitSubType_0005"},
            time_value=15,
            time_unit_uid=self.day_uid,
            is_global_anchor_visit=False,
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
        consecutive_visit_group = (
            f"{second_visit.visit_short_name}-{third_visit.visit_short_name}"
        )
        visit_service.assign_visit_consecutive_group(
            study_uid=self.study.uid,
            visits_to_assign=[second_visit.uid, third_visit.uid],
            overwrite_visit_from_template=None,
        )
        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items

        self.assertEqual(len(all_visits), 3)
        self.assertEqual(all_visits[1].consecutive_visit_group, consecutive_visit_group)
        self.assertEqual(all_visits[2].consecutive_visit_group, consecutive_visit_group)

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

        all_available_consecutive_groups = visit_service.get_consecutive_groups(
            study_uid=self.study.uid
        )
        self.assertEqual(len(all_available_consecutive_groups), 1)
        self.assertEqual(
            all_available_consecutive_groups[0].group_name, consecutive_visit_group
        )

        # locking and unlocking to create multiple study value relationships on the existent StudySelections
        TestUtils.lock_and_unlock_study(
            study_uid=self.study.uid,
            reason_for_lock_term_uid=self.reason_for_lock_term_uid,
            reason_for_unlock_term_uid=self.reason_for_unlock_term_uid,
        )

        visit_service.remove_visit_consecutive_group(
            study_uid=self.study.uid,
            consecutive_visit_group_uid=all_available_consecutive_groups[0].uid,
        )
        all_visits = visit_service.get_all_visits(study_uid=self.study.uid).items
        self.assertEqual(len(all_visits), 3)
        self.assertIsNone(all_visits[1].consecutive_visit_group_uid)
        self.assertIsNone(all_visits[2].consecutive_visit_group_uid)

        all_available_consecutive_groups = visit_service.get_consecutive_groups(
            study_uid=self.study.uid
        )
        self.assertEqual(len(all_available_consecutive_groups), 0)

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(all_visits, self.study.uid)

    def test_consecutive_visit_group_name(self):
        """Test name of consecutive_visit_group_name when merging visit < 10 with visit >= 10"""

        study = TestUtils.create_study()
        visit_service: StudyVisitService = StudyVisitService(study_uid=study.uid)

        study_epoch = TestUtils.create_study_epoch(
            study_uid=study.uid, epoch_subtype="EpochSubType_0001"
        )

        study_visits = []
        for idx in range(12):
            visit_input = generate_default_input_data_for_visit()
            visit_input.update(time_value=idx, time_unit_uid=self.day_uid)
            study_visits.append(
                TestUtils.create_study_visit(
                    study_uid=study.uid, study_epoch_uid=study_epoch.uid, **visit_input
                )
            )

        visit_service.assign_visit_consecutive_group(
            study_uid=study.uid,
            visits_to_assign=[
                study_visits[-2].uid,
                study_visits[-5].uid,
                study_visits[-4].uid,
                study_visits[-3].uid,
            ],
            overwrite_visit_from_template=None,
        )

        visits_grouped = visit_service.get_all_visits(study_uid=study.uid).items

        assert (
            visits_grouped[-2].consecutive_visit_group
            == f"{study_visits[-5].visit_short_name}-{study_visits[-2].visit_short_name}"
        )

        # check lite version of get_all_visits returns the same visits as normal version
        assert_get_all_visits_lite_compares(visits_grouped, study.uid)
