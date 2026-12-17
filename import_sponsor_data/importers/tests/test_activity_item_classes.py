from ..run_import_activities import Activities

AIC = {
    "uid": "ActivityInstanceClass_000001",
    "name": "GeneralObservation",
    "mandatory": False,
    "is_adam_param_specific_enabled": False,
    "is_additional_optional": True,
    "is_default_linked": False,
    "is_for_derived": False,
    "is_for_collected": True,
}
NEW = {
    "name": "reference_id",
    "library_name": "Sponsor",
    "role_uid": "CTTerm_role",
    "data_type_uid": "CTTerm_text",
    "activity_instance_classes": [AIC],
}
EXISTING = {
    "name": "reference_id",
    "library_name": "Sponsor",
    "role": {"uid": "CTTerm_role"},
    "semtcdt": {"uid": "CTTerm_text"},
    "activity_instance_classes": [
        {**AIC, "uid": "ActivityInstanceClass_000011", "name": "Comments"},
        AIC,
    ],
}


def test_extra_instance_class_links_and_semtcdt_are_not_differences():
    assert Activities(api=object()).are_item_classes_equal(NEW, EXISTING)


def test_changed_instance_class_link_is_a_difference():
    existing = {**EXISTING, "activity_instance_classes": [{**AIC, "mandatory": True}]}
    assert not Activities(api=object()).are_item_classes_equal(NEW, existing)
