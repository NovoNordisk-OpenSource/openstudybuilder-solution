import asyncio

from ..run_import_activities import Activities

CSV = "datafiles/sponsor_library/activity/activity_instance_class.csv"


class FakeApi:
    """Empty database: every class gets created, recording the parent it was created with."""

    def __init__(self):
        self.created = {}

    def get_all_from_api(self, path):
        return []

    def response_to_dict(self, items, identifier):
        return {item[identifier]: item for item in items}

    async def post_then_approve(self, data, session, approve):
        name = data["body"]["name"]
        self.created[name] = data["body"].get("parent_uid")
        return {"uid": f"uid-{name}", "name": name}


def test_instance_classes_are_created_with_their_parent():
    api = FakeApi()
    asyncio.run(Activities(api=api).handle_activity_instance_classes(CSV, None))

    assert api.created["GeneralObservation"] is None
    assert api.created["SubjectObservation"] == "uid-GeneralObservation"
    assert api.created["Finding"] == "uid-SubjectObservation"
    assert api.created["NumericFindings"] == "uid-Finding"
