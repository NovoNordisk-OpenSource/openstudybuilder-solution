def object_diff(objt1, objt2=None) -> list[str]:
    """
    Calculate difference table between pydantic objects and return only those fields in the payload that have changed
    """
    if objt2 is None:
        return []

    return [name for name in objt1 if objt1[name] != objt2[name]]


def get_otv(version_object_class, object1, object2=None):
    """
    Creates object of the version_object_class extending object object1
    with the differences with object object2
    """

    changes = object_diff(object1, object2) if object2 is not None else []
    return version_object_class(changes=changes, **object1)


def calculate_diffs(result_list, version_object_class):
    """
    Calculates differences in a list of results and push the comparison results
    to a version_object_class object.
    Returns list of version_class_objects
    """

    if len(result_list) == 0:
        return []
    otv = get_otv(version_object_class, result_list[-1])
    return_list = [otv]
    for i in reversed(range(len(result_list) - 1)):
        item = result_list[i]
        otv = get_otv(version_object_class, item, result_list[i + 1])
        return_list.append(otv)

    return list(reversed(return_list))
