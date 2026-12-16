@REQ_ID:novo-osb-urs-preservation-traceability-gxp-process @REQ_ID:novo-osb-urs-manage-study-design-structure
@impact:data_schema
@impact:business_rules
Feature: API-defined database integrity
    Consolidated checks using Cypher from clinical-mdr-api ``db_integrity_checks.QUERIES``.

    Scenario: All non-deleted studies pass API integrity checks
        Given the database is reachable and has content
        Then all API database integrity checks pass for non-deleted studies
