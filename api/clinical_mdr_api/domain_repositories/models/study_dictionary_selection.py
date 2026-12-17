from neomodel import One, RelationshipFrom, RelationshipTo, ZeroOrMore

from clinical_mdr_api.domain_repositories.models.dictionary import DictionaryTermRoot
from clinical_mdr_api.domain_repositories.models.generic import ClinicalMdrRel
from clinical_mdr_api.domain_repositories.models.study import StudyValue
from clinical_mdr_api.domain_repositories.models.study_selections import StudySelection
from common.neomodel import BooleanProperty, StringProperty


class StudyDictionarySelection(StudySelection):
    study_value = RelationshipFrom(
        StudyValue, "HAS_STUDY_DICTIONARY_SELECTION", cardinality=ZeroOrMore
    )
    status = StringProperty()
    description = StringProperty()
    automatically_created = BooleanProperty()
    has_dictionary_term = RelationshipTo(
        DictionaryTermRoot,
        "HAS_DICTIONARY_TERM",
        model=ClinicalMdrRel,
        cardinality=One,
    )
