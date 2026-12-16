# Test data for the example task. Two purposes:
#
# 1. Violate the invariant `verify` checks. Without this, the
#    pre-`apply` `with pytest.raises(AssertionError): task.verify(...)`
#    in the generic test runner would not fire and the test would fail
#    before the correction ever ran.
#
# 2. Exercise the algorithm's edge cases. The `LINKS_TO` rel between two
#    `CorrectionDummyNode`s confirms that `DETACH DELETE` removes
#    relationships too; the unrelated `Keep` node is the **control row**
#    that proves the label filter works (it must survive the
#    correction).
#
# The runner splits this string on `";\n"` (semicolon + newline) — keep
# that separator in mind when adding more statements.

TEST_DATA = """
CREATE (a:CorrectionDummyNode {name: 'alpha'});
CREATE (b:CorrectionDummyNode {name: 'beta'});
CREATE (c:CorrectionDummyNode {name: 'gamma'})-[:LINKS_TO]->(:CorrectionDummyNode {name: 'delta'});
CREATE (k:Keep {name: 'survivor'})
"""
