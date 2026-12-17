import re
import tempfile
import unittest
from pathlib import Path

from importers.csv_checks.codelists import check_codelists_and_terms
from importers.csv_checks.core import BOM, read_csv_file
from importers.csv_checks.rules import RULES, RULES_BY_ID

PACKAGE = Path(__file__).resolve().parents[1] / "csv_checks"
MONOREPO = Path(__file__).resolve().parents[3]

DEFINITIONS_HEADER = "library,catalogue,legacy_codelist_id,legacy_codelist_name,new_codelist_name,template_parameter,submission_value,codes_submission_value,preferred_term,definition,extensible,ordinal,synonyms,href"
TERMS_HEADER = "CODELIST_SUBMVAL,TERM_SUBMVAL,SPONSOR_NAME,SPONSOR_NAME_SENTENCE_CASE,NCI_PREFERRED_NAME,ORDER,CONCEPT_ID,USE_EXISTING_CL_TERM,DEFINITION,ORDINAL"


def definition(submval, name, catalogue="OSB CT", codes="", ordinal="N"):
    return f"Sponsor,{catalogue},,,{name},N,{submval},{codes},{name},Definition of {name},Y,{ordinal},,"


def term(
    codelist,
    submval,
    name,
    order="1",
    sentence_case=None,
    use_existing="",
    definition_text=None,
    ordinal="",
):
    sentence_case = name.lower() if sentence_case is None else sentence_case
    definition_text = (
        f"Definition of {name}" if definition_text is None else definition_text
    )
    return f"{codelist},{submval},{name},{sentence_case},{name},{order},,{use_existing},{definition_text},{ordinal}"


class PointerTest(unittest.TestCase):
    def test_every_pointer_marker_is_in_its_file(self):
        for rule in RULES:
            for pointer in rule.enforced_in + rule.tests:
                path = MONOREPO / pointer.path
                if not path.exists() and pointer.path.startswith("api/"):
                    continue  # The API is not part of the import image.
                with self.subTest(rule=rule.id, path=pointer.path):
                    self.assertTrue(path.exists(), f"{pointer.path} does not exist")
                    self.assertTrue(
                        pointer.marker in path.read_text(encoding="utf-8"),
                        f"'{pointer.marker}' not found in {pointer.path}",
                    )

    def test_rules_in_code_and_registry_agree(self):
        source = "\n".join(
            path.read_text(encoding="utf-8")
            for path in PACKAGE.glob("*.py")
            if path.name != "rules.py"
        )
        used = set(re.findall(r'"((?:CSV|CL|TM)-[A-Z-]+)"', source))
        self.assertEqual(used, set(RULES_BY_ID))


class CheckTestCase(unittest.TestCase):
    def check(self, definitions, *term_files, raw_files=()):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for index, lines in enumerate(
                [[DEFINITIONS_HEADER, *definitions]]
                + [[TERMS_HEADER, *rows] for rows in term_files]
            ):
                path = Path(directory) / f"file_{index}.csv"
                path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                paths.append(path)
            for index, text in enumerate(raw_files):
                path = Path(directory) / f"raw_{index}.csv"
                path.write_text(text, encoding="utf-8")
                paths.append(path)
            files = [read_csv_file(path) for path in paths]
            # As the command line does: file findings for every file, then the codelist checks.
            findings = [
                finding for csv_file in files for finding in csv_file.read_findings
            ]
            return findings + check_codelists_and_terms(files)

    def rules(self, findings):
        return sorted(finding.rule for finding in findings)


class DefinitionChecksTest(CheckTestCase):
    def test_duplicate_submission_value_and_name(self):
        findings = self.check(
            [
                definition("AAA", "Alpha"),
                definition("AAA", "Beta"),
                definition("CCC", "Alpha"),
            ]
        )
        self.assertEqual(
            self.rules(findings), ["CL-DUPLICATE-NAME", "CL-DUPLICATE-SUBMVAL"]
        )

    def test_unknown_paired_codelist(self):
        findings = self.check([definition("AAA", "Alpha", codes="AAACD")])
        self.assertEqual(self.rules(findings), ["CL-PAIR-UNKNOWN"])


class TermRowChecksTest(CheckTestCase):
    def test_valid_rows_have_no_findings(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [term("AAA", "ONE", "One"), term("AAA", "TWO", "Two", order="")],
        )
        self.assertEqual(findings, [])

    def test_sentence_case_must_match_name(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [term("AAA", "ONE", "One", sentence_case="won")],
        )
        self.assertEqual(self.rules(findings), ["TM-SENTENCE-CASE"])

    def test_order(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [
                term("AAA", "ONE", "One", order="0"),
                term("AAA", "TWO", "Two", order="first"),
            ],
        )
        self.assertEqual(
            self.rules(findings), ["TM-ORDER-NOT-INTEGER", "TM-ORDER-NOT-POSITIVE"]
        )

    def test_ordinal(self):
        findings = self.check(
            [definition("AAA", "Alpha"), definition("BBB", "Beta", ordinal="Y")],
            [
                term("AAA", "ONE", "One", ordinal="1"),
                term("BBB", "TWO", "Two", ordinal="x"),
                term("AAA|BBB", "SIX", "Six", ordinal="1|2|3"),
            ],
        )
        self.assertEqual(
            self.rules(findings),
            ["TM-ORDINAL-COUNT", "TM-ORDINAL-NOT-ORDINAL", "TM-ORDINAL-NUMBER"],
        )

    def test_row_without_concept_id_or_definition_is_skipped(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [term("AAA", "ONE", "One", definition_text="")],
        )
        self.assertEqual(self.rules(findings), ["TM-SKIPPED"])

    def test_codelist_outside_definitions(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [term("CDISCCL", "ONE", "One"), term("CDISCCL", "TWO", "Two")],
        )
        self.assertEqual(self.rules(findings), ["TM-CODELIST-NOT-SPONSOR"])
        self.assertIn("2 row(s)", findings[0].message)

    def test_byte_order_mark_in_a_terms_file(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            raw_files=[BOM + TERMS_HEADER + "\n" + term("AAA", "ONE", "One") + "\n"],
        )
        self.assertEqual(self.rules(findings), ["CSV-CHARACTERS"])
        self.assertIn("byte order mark", findings[0].message)

    def test_other_files_are_only_checked_for_characters(self):
        order_file = "CODELIST_SUBMVAL,TERM_SUBMVAL,ORDER\nAAA,ONE,1\n"
        findings = self.check([definition("AAA", "Alpha")], raw_files=[order_file])
        self.assertEqual(findings, [])
        findings = self.check(
            [definition("AAA", "Alpha")], raw_files=[BOM + order_file]
        )
        self.assertEqual(self.rules(findings), ["CSV-CHARACTERS"])

    def test_invisible_and_garbled_characters(self):
        no_break_space, control, zero_width = chr(0xA0), chr(0x92), chr(0x200B)
        text = f"name,note\nA{no_break_space}B,x\nC{control}D,y\nE,F{zero_width}\nplain,ok\n"
        findings = self.check([definition("AAA", "Alpha")], raw_files=[text])
        self.assertEqual([finding.line for finding in findings], [2, 3, 4])
        self.assertIn("U+00A0 (no-break space)", findings[0].message)
        self.assertIn("U+0092 (control character)", findings[1].message)
        self.assertIn("U+200B (zero width space)", findings[2].message)

    def test_printable_non_ascii_text_is_allowed(self):
        text = "name,note\nCrohn’s “disease”,≤ 5 – ≥ 2 · µg/L ™ é\n\tTabbed,line\r\n"
        findings = self.check([definition("AAA", "Alpha")], raw_files=[text])
        self.assertEqual(findings, [])


class CrossRowChecksTest(CheckTestCase):
    def test_duplicate_submission_value_ignores_case(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [term("AAA", "ONE", "One"), term("AAA", "one", "Uno")],
        )
        self.assertEqual(self.rules(findings), ["TM-DUPLICATE-SUBMVAL"])

    def test_duplicate_name(self):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [
                term("AAA", "ONE", "One"),
                term("AAA", "UNO", "One", definition_text="Other"),
            ],
        )
        self.assertEqual(self.rules(findings), ["TM-DUPLICATE-NAME"])

    def test_use_existing_term_that_no_row_adds(self):
        findings = self.check(
            [definition("AAA", "Alpha"), definition("BBB", "Beta")],
            [term("AAA", "ONE", "One")],
            [term("BBB", "Uno", "Uno", use_existing="AAA:TWO")],
        )
        self.assertEqual(self.rules(findings), ["TM-USE-EXISTING-UNKNOWN"])

    def test_use_existing_term_in_the_same_file(self):
        findings = self.check(
            [definition("AAA", "Alpha"), definition("BBB", "Beta")],
            [
                term("AAA", "ONE", "One"),
                term("BBB", "ONE", "One", use_existing="AAA:ONE"),
            ],
        )
        self.assertEqual(self.rules(findings), ["TM-USE-EXISTING-SAME-FILE"])

    def test_new_submission_value_in_paired_codelist_relies_on_pairing(self):
        findings = self.check(
            [
                definition(
                    "XXTEST", "Test Name", catalogue="SDTM CT", codes="XXTESTCD"
                ),
                definition("XXTESTCD", "Test Code", catalogue="SDTM CT"),
            ],
            [term("XXTESTCD", "DRUGA", "Drug A")],
            [
                term(
                    "XXTEST",
                    "Drug A Concentration",
                    "Drug A Concentration",
                    use_existing="XXTESTCD:DRUGA",
                )
            ],
        )
        self.assertEqual(self.rules(findings), ["TM-RELIES-ON-PAIRING"])

    def test_new_submission_value_in_same_catalogue_is_rejected(self):
        findings = self.check(
            [definition("AAA", "Alpha"), definition("BBB", "Beta")],
            [term("AAA", "ONE", "One")],
            [term("BBB", "UNO", "One")],
        )
        self.assertEqual(self.rules(findings), ["TM-SHARED-SUBMVAL"])

    def test_new_submission_value_in_another_catalogue_is_allowed(self):
        findings = self.check(
            [
                definition("AAA", "Alpha"),
                definition("BBB", "Beta", catalogue="SDTM CT"),
            ],
            [term("AAA", "ONE", "One")],
            [term("BBB", "UNO", "One")],
        )
        self.assertEqual(findings, [])

    def test_new_submission_value_in_codelist_outside_definitions_cannot_be_verified(
        self,
    ):
        findings = self.check(
            [definition("AAA", "Alpha")],
            [term("AAA", "ONE", "One")],
            [term("CDISCCL", "UNO", "One")],
        )
        self.assertEqual(
            self.rules(findings),
            ["TM-CODELIST-NOT-SPONSOR", "TM-SHARED-SUBMVAL-UNVERIFIED"],
        )


if __name__ == "__main__":
    unittest.main()
