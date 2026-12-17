# Test data for the property-rewrite example. Serves the same two purposes
# as example_task_1's data:
#
# 1. Violate the invariant `verify` checks. The two `bad value` widgets make
#    the pre-`apply` `with pytest.raises(AssertionError): task.verify(...)`
#    in the generic test runner fire.
#
# 2. Exercise edge cases. The `already-good` widget confirms the fix is
#    scoped to bad values (idempotent, doesn't churn good rows); the `Gadget`
#    is the **control row** — same `status: 'bad value'` but a different label,
#    so it proves the label filter works and must survive unchanged.
#
# The runner splits this string on `";\n"` (semicolon + newline) — keep that
# separator in mind when adding more statements.

TEST_DATA = """
CREATE (:Widget {name: 'w1', status: 'bad value'});
CREATE (:Widget {name: 'w2', status: 'bad value'});
CREATE (:Widget {name: 'w3', status: 'good value'});
CREATE (:Gadget {name: 'g1', status: 'bad value'})
"""
