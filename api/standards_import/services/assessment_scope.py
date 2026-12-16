"""Which concepts the sponsor impact assessment must leave alone, and why.

An analysis finding that is still open, or decided but not yet applied by a re-analysis,
means the staged value of some concept is a placeholder. A sponsor impact finding about
that concept would be made against a value that is not the one that will land in MDR, so
the assessment skips it and reports that it did, rather than refusing the whole release.

What a finding taints follows its shape, the same one `get_finding_counts_by_term`
encodes: a finding naming a term as `related_concept_id` is about that (codelist, term)
membership; otherwise it is about the codelist or term it is `concept_id` of.
"""

from dataclasses import dataclass
from typing import Any

from standards_import.models.inconsistencies import EntityType


@dataclass(frozen=True)
class AssessmentScope:
    """What the assessment skips: whole codelists, whole terms, single memberships."""

    codelists: frozenset[str] = frozenset()
    terms: frozenset[str] = frozenset()
    memberships: frozenset[tuple[str, str]] = frozenset()

    @classmethod
    def from_findings(cls, findings: list[dict[str, Any]]) -> AssessmentScope:
        codelists: set[str] = set()
        terms: set[str] = set()
        memberships: set[tuple[str, str]] = set()
        for finding in findings:
            if finding.get("related_concept_id"):
                memberships.add((finding["concept_id"], finding["related_concept_id"]))
            elif finding["entity_type"] == EntityType.TERM.value:
                terms.add(finding["concept_id"])
            else:
                codelists.add(finding["concept_id"])
        return cls(frozenset(codelists), frozenset(terms), frozenset(memberships))

    def __bool__(self) -> bool:
        return bool(self.codelists or self.terms or self.memberships)

    def skips_codelist(self, codelist_uid: str) -> bool:
        return codelist_uid in self.codelists

    def skips_term(self, term_uid: str) -> bool:
        return term_uid in self.terms

    def skips_membership(self, codelist_uid: str, term_uid: str) -> bool:
        return (
            codelist_uid in self.codelists
            or term_uid in self.terms
            or (codelist_uid, term_uid) in self.memberships
        )

    def count(self) -> int:
        return len(self.codelists) + len(self.terms) + len(self.memberships)

    def retained_keys(self) -> dict[str, list[str]]:
        """The scope as plain lists, for a query that must leave these findings alone."""

        return {
            "codelists": sorted(self.codelists),
            "terms": sorted(self.terms),
            "memberships": sorted(
                f"{codelist_uid}|{term_uid}"
                for codelist_uid, term_uid in self.memberships
            ),
        }
