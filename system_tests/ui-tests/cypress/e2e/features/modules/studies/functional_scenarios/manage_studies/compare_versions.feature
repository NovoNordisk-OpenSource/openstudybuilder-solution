@REQ_ID:novo-osb-urs-status-versioning-study-definition
Feature: Studies - Manage Study - Compare Versions

    As a system user,
    I want the system to ensure [Scenario],
    So that I must be able to make complete and consistent specification of study structure, including arms, branches, cohorts, elements and design matrix.

    Background: User is logged in and study has been selected
        Given The user is logged in

    Scenario: [Draft][Create] User must be able to add new Study
        Given The '/studies/select_or_add_study/active' page is opened
        And User waits for the table
        And The Add Study button is clicked
        When New study project id, study number and study acronym are filled in
        And User intercepts all available studies request
        And Form save button is clicked
        Then The pop up displays 'Study added'
        And User waits for available studies request
        And Study is found
        Then The study is visible within the table

    Scenario: [Test data] User must be able to set Study Core Attributes, Title and Registry Identifiers
        And User selects newly created CDISC study
        Given The page 'study_status/core_attributes' is opened for current study
        When User clicks edit content button
        And Edit Study Attributes window is opened
        And The Project name input field is disabled for edition
        And The Brand name input field is disabled for edition
        And The Study ID input field is disabled for edition
        And The Study Acronym value is updated with 'updated v1'
        And Form save button is clicked
        Then The Study Acronym value is visible in the table
        Given The page 'study_title' is opened for current study
        And User intercepts request with available studies
        When The 'Edit study title' button is clicked
        And User waits for request with available studies
        And User sets study title as 'Study title v1'
        And User sets study short title as 'Study short title v1'
        And Action is confirmed by clicking save
        Then The study title is displayed as 'Study title v1'
        And The study short title is displayed as 'Study short title v1'
        Given The page 'registry_identifiers' is opened for current study
        And User waits for the table
        When The edit content button is clicked
        When The identifiers are set with following data
            | identifier                                        | value         |
            | ClinicalTrials.gov ID                             | RI_1 v1       |
            | EUDRACT ID                                        | RI_2 v1       |
            | Universal Trial Number (UTN)                      | RI_3 v1       |
            | Japanese Trial Registry ID (JAPIC)                | RI_4 v1       |
            | Investigational New Drug Application (IND) Number | RI_5 v1       |
            | EU Trial Number                                   | RI_6 v1       |
            | CIV-ID/SIN Number                                 | RI_7 v1       |
            | National Clinical Trial Number                    | RI_8 v1       |
            | Japanese Trial Registry Number                    | RI_9 v1       |
            | NMPA Number                                       | RI_10 v1      |
            | EUDAMED number                                    | RI_11 v1      |
            | Investigational Device Exemption Number           | RI_12 v1      |
        And Form save button is clicked
        And The form is no longer available
        Given The page 'study_properties/type' is opened for current study
        When The edit content button is clicked
        And The study type is set as 'Observational'
        And Form save button is clicked
        Given The study type is visible as 'Observational'
        Given The page 'study_properties/attributes' is opened for current study
        When The edit content button is clicked
        When The study intervention type is set as 'Medical Device'
        And Form save button is clicked
        Then The study intervention type visible as 'Medical Device'
        #Given The page 'population' is opened for current study
        #When The edit content button is clicked
        #When User sets study therapeutic area as 'Growth hormone deficiency'
        #And Form save button is clicked
        #And The form is no longer available
        #Then The study Therapeutic area is visible as 'Growth hormone deficiency'
        Given The page 'selection_criteria/Dosing%20Criteria' is opened for current study
        When User clicks add study criteria button
        And User selects to create criteria from scratch
        And Form continue button is clicked
        When Study criteria value is set to 'E2E dosing criteria v1'
        And Form continue button is clicked
        And Form save button is clicked
        Then User searches for 'E2E dosing criteria v1'
        Given [API] The epoch with type 'Pre Treatment' and subtype 'Run-in' exists in selected study
        And [API] Uid of study type 'Investigational Arm' is fetched
        And [API] The Study Arm with name 'Arm1' exists within selected study
        And [API] The static visit data is fetched
        And [API] The dynamic visit data is fetched: contact mode 'On Site Visit', time reference 'Global anchor visit', type 'Pre-screening', epoch 'Run-in'
        And [API] The visit with following attributes is created: isGlobalAnchor 1, visitWeek 0
        And [API] The dynamic visit data is fetched: contact mode 'On Site Visit', time reference 'Global anchor visit', type 'Randomisation', epoch 'Run-in'
        And [API] The visit with following attributes is created: isGlobalAnchor 0, visitWeek 1
        And [API] Get SoA Group 'INFORMED CONSENT' id
        And [API] Get class uid for activity instance creation
        And [API] Group and subgroup are created and approved to be used for activity creation
        And [API] Activity with data collection set to 1 and 'FirstActivity' included in the name is created and approved
        And [API] The activity instance with name 'FirstInstance_API_' and isRequriedForActivity set to true is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 0 in selected study

    Scenario: [Lock][Unlock] User must be able to lock existing study
        And User selects newly created CDISC study
        And The page 'study_status/study_status' is opened for current study
        When The lock study request is intercepted
        And User clicks lock study button
        And User waits for 1 seconds
        And User sets reson for change of study status to 'Other'
        And The user provides protocol major version '0'
        And The user provides protocol minor version '1'
        And The user provides explanation for other reason
        And Action is confirmed by clicking save
        And User waits for lock study request
        Then The study is displayed as locked with 'Other' as a reason
        And The procotol version is displayed in table as '0.1'
        When The unlock study request is intercepted
        And User clicks unlock study button
        And User waits for 1 seconds
        And User sets reson for change of study status to 'Study Specification Updates'
        And Action is confirmed by clicking save
        And User waits for unlock study request
        Then The study is displayed as unlocked with 'Study Specification Updates' as a reason

    Scenario: [Test data] User must be able to modify Study Core Attributes, Title, Properties, Criteria, Registry Identifiers, Arms, Epochs, Visits, Activities and Activity Instances
        And User selects newly created CDISC study
        And [API] The epoch with type 'Treatment' and subtype 'Intervention' exists in selected study
        And [API] Uid of study type 'Comparator Arm' is fetched
        And [API] The Study Arm with name 'Arm2' exists within selected study
        And [API] The Study Arm with name 'Arm3' exists within selected study
        And [API] The Study Branch is created within selected study
        And [API] The Study Cohort is created within selected study
        And [API] Uids are fetched for element subtype 'Run-in'
        And [API] Element is created for the current study
        And [API] Link Study Element to Epoch and Study Arm within selected study
        And [API] The static visit data is fetched
        And [API] The dynamic visit data is fetched: contact mode 'On Site Visit', time reference 'Global anchor visit', type 'Randomisation', epoch 'Intervention'
        And [API] The visit with following attributes is created: isGlobalAnchor 0, visitWeek 2
        And [API] Get SoA Group 'INFORMED CONSENT' id
        And [API] Get class uid for activity instance creation
        And [API] Group and subgroup are created and approved to be used for activity creation
        And [API] Activity with data collection set to 1 and 'SecondActivity' included in the name is created and approved
        And [API] The activity instance with name 'SecondInstance_API_' and isRequriedForActivity set to true is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 1 in selected study
        Given The page 'registry_identifiers' is opened for current study
        And User waits for the table
        When The edit content button is clicked
        When The identifiers are set with following data
            | identifier                                        | value         |
            | ClinicalTrials.gov ID                             | RI_1 v2       |
            | EUDRACT ID                                        | RI_2 v2       |
            | Universal Trial Number (UTN)                      | RI_3 v2       |
            | Japanese Trial Registry ID (JAPIC)                | RI_4 v2       |
            | Investigational New Drug Application (IND) Number | RI_5 v2       |
            | EU Trial Number                                   | RI_6 v2       |
            | CIV-ID/SIN Number                                 | RI_7 v2       |
            | National Clinical Trial Number                    | RI_8 v2       |
            | Japanese Trial Registry Number                    | RI_9 v2       |
            | NMPA Number                                       | RI_10 v2      |
            | EUDAMED number                                    | RI_11 v2      |
            | Investigational Device Exemption Number           | RI_12 v2      |
        And Form save button is clicked
        And The form is no longer available
        Given The page 'study_title' is opened for current study
        And User intercepts request with available studies
        When The 'Edit study title' button is clicked
        And User waits for request with available studies
        And User sets study title as 'Study title v2'
        And User sets study short title as 'Study short title v2'
        And Action is confirmed by clicking save
        Then The study title is displayed as 'Study title v2'
        And The study short title is displayed as 'Study short title v2'
        Given The page 'study_properties/type' is opened for current study
        When The edit content button is clicked
        And The study type is set as 'Interventional'
        And Form save button is clicked
        Given The study type is visible as 'Interventional'
        Given The page 'study_properties/attributes' is opened for current study
        When The edit content button is clicked
        When The study intervention type is set as 'Gene Therapy'
        And Form save button is clicked
        Then The study intervention type visible as 'Gene Therapy'
        #Given The page 'population' is opened for current study
        #When The edit content button is clicked
        #When User sets study therapeutic area as "Alzheimer's disease"
        #And User deselects study therapeutic area 'Growth hormone deficiency'
        #And Form save button is clicked
        #And The form is no longer available
        #Then The study Therapeutic area is visible as "Alzheimer's disease"
        Given The page 'selection_criteria/Dosing%20Criteria' is opened for current study
        When User clicks add study criteria button
        And User selects to create criteria from scratch
        And Form continue button is clicked
        When Study criteria value is set to 'E2E dosing criteria v2'
        And Form continue button is clicked
        And Form save button is clicked
        Then User searches for 'E2E dosing criteria v2'

    Scenario: [Compare Versions] User must be able to access the page for comparing study versions
        Given User selects newly created CDISC study
        When The page 'study_comparison' is opened for current study
        Then User is presented with correct title for study version compare page

    Scenario: [Compare Versions] User must be able to compare latest version to the previous one
        And User selects newly created CDISC study
        And The page 'study_comparison' is opened for current study
        And User selects 'Current draft' as Version A to compare from
        And User selects 'LOCKED, RELEASED' as Version B to compare to
        And User clicks compare versions button
        Then The study versions comparison is loaded
        And The study version comparison summary shows correct value of '1 added' items
        And The study version comparison summary shows correct value of '32 removed' items
        And The study version comparison summary shows correct value of '3 modified' items
        And The study version comparison summary shows correct value of '0 recreated' items
        And The study version comparison summary shows correct value of '24 unchanged' items
        And The study version comparison details shows correct value '1 modified' for 'Study definition'
        And The study version comparison details shows correct value '1 added' for 'Standard versions'
        And The study version comparison details shows correct value '1 removed' for 'Study design class'
        And The study version comparison details shows correct value '2 removed' for 'Study arms'
        And The study version comparison details shows correct value '1 unchanged' for 'Study arms'
        And The study version comparison details shows correct value '1 removed' for 'Study branch arms'
        And The study version comparison details shows correct value '1 removed' for 'Study cohorts'
        And The study version comparison details shows correct value '1 removed' for 'Study epochs'
        And The study version comparison details shows correct value '1 modified' for 'Study epochs'
        And The study version comparison details shows correct value '1 removed' for 'Study elements'
        And The study version comparison details shows correct value '1 removed' for 'Study design cells'
        And The study version comparison details shows correct value '1 removed' for 'Study visits'
        And The study version comparison details shows correct value '2 unchanged' for 'Study visits'
        And The study version comparison details shows correct value '1 removed' for 'Study criteria'
        And The study version comparison details shows correct value '1 unchanged' for 'Study criteria'
        And The study version comparison details shows correct value '1 modified' for 'SoA groups'
        And The study version comparison details shows correct value '1 removed' for 'Study activity groups'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity groups'
        And The study version comparison details shows correct value '1 removed' for 'Study activity subgroups'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity subgroups'
        And The study version comparison details shows correct value '1 removed' for 'Study activities'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activities'
        And The study version comparison details shows correct value '1 removed' for 'Study activity instances'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity instances'
        And The study version comparison details shows correct value '1 removed' for 'Study activity schedules'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity schedules'
        And The study version comparison details shows correct value '1 unchanged' for 'Preferred time unit'
        And The study version comparison details shows correct value '1 unchanged' for 'Preferred time unit (protocol SoA)'
        And The study version comparison details shows correct value '1 unchanged' for 'SoA preferences'
        And The study version comparison details shows correct value '17 removed' for 'Relationships between study components'
        And The study version comparison details shows correct value '12 unchanged' for 'Relationships between study components'

    Scenario: [Compare Versions] User must be able to compare latest version to the previous one (only diff)
        And User selects newly created CDISC study
        And The page 'study_comparison' is opened for current study
        And User selects 'Current draft' as Version A to compare from
        And User selects 'LOCKED, RELEASED' as Version B to compare to
        And User turns on the show only differences switch
        And User clicks compare versions button
        Then The study versions comparison is loaded
        And The study version comparison summary shows correct value of '1 added' items
        And The study version comparison summary shows correct value of '32 removed' items
        And The study version comparison summary shows correct value of '3 modified' items
        And The study version comparison summary shows correct value of '0 recreated' items
        And The study version comparison summary do not show the unchanged items
        And The study version comparison details shows correct value '1 modified' for 'Study definition'
        And The study version comparison details shows correct value '1 added' for 'Standard versions'
        And The study version comparison details shows correct value '1 removed' for 'Study design class'
        And The study version comparison details shows correct value '2 removed' for 'Study arms'
        And The study version comparison details do not show value of unchanged items for 'Study arms'
        And The study version comparison details shows correct value '1 removed' for 'Study branch arms'
        And The study version comparison details shows correct value '1 removed' for 'Study cohorts'
        And The study version comparison details shows correct value '1 removed' for 'Study epochs'
        And The study version comparison details shows correct value '1 modified' for 'Study epochs'
        And The study version comparison details shows correct value '1 removed' for 'Study elements'
        And The study version comparison details shows correct value '1 removed' for 'Study design cells'
        And The study version comparison details shows correct value '1 removed' for 'Study visits'
        And The study version comparison details do not show value of unchanged items for 'Study visits'
        And The study version comparison details shows correct value '1 removed' for 'Study criteria'
        And The study version comparison details do not show value of unchanged items for 'Study criteria'
        And The study version comparison details shows correct value '1 modified' for 'SoA groups'
        And The study version comparison details shows correct value '1 removed' for 'Study activity groups'
        And The study version comparison details do not show value of unchanged items for 'Study activity groups'
        And The study version comparison details shows correct value '1 removed' for 'Study activity subgroups'
        And The study version comparison details do not show value of unchanged items for 'Study activity subgroups'
        And The study version comparison details shows correct value '1 removed' for 'Study activities'
        And The study version comparison details do not show value of unchanged items for 'Study activities'
        And The study version comparison details shows correct value '1 removed' for 'Study activity instances'
        And The study version comparison details do not show value of unchanged items for 'Study activity instances'
        And The study version comparison details shows correct value '1 removed' for 'Study activity schedules'
        And The study version comparison details do not show value of unchanged items for 'Study activity schedules'
        And The study version comparison details do not show 'Preferred time unit' if nothing changed
        And The study version comparison details do not show 'Preferred time unit (protocol SoA)' if nothing changed
        And The study version comparison details do not show 'SoA preferences' if nothing changed
        And The study version comparison details shows correct value '17 removed' for 'Relationships between study components'
        And The study version comparison details do not show value of unchanged items for 'Relationships between study components'

    Scenario: [Compare Versions] User must be able to compare previous version to the latest one
        And User selects newly created CDISC study
        And The page 'study_comparison' is opened for current study
        And User selects 'LOCKED, RELEASED' as Version A to compare from
        And User selects 'Current draft' as Version B to compare to
        And User clicks compare versions button
        Then The study versions comparison is loaded
        And The study version comparison summary shows correct value of '32 added' items
        And The study version comparison summary shows correct value of '1 removed' items
        And The study version comparison summary shows correct value of '3 modified' items
        And The study version comparison summary shows correct value of '0 recreated' items
        And The study version comparison summary shows correct value of '24 unchanged' items
        And The study version comparison details shows correct value '1 modified' for 'Study definition'
        And The study version comparison details shows correct value '1 removed' for 'Standard versions'
        And The study version comparison details shows correct value '1 added' for 'Study design class'
        And The study version comparison details shows correct value '2 added' for 'Study arms'
        And The study version comparison details shows correct value '1 unchanged' for 'Study arms'
        And The study version comparison details shows correct value '1 added' for 'Study branch arms'
        And The study version comparison details shows correct value '1 added' for 'Study cohorts'
        And The study version comparison details shows correct value '1 added' for 'Study epochs'
        And The study version comparison details shows correct value '1 modified' for 'Study epochs'
        And The study version comparison details shows correct value '1 added' for 'Study elements'
        And The study version comparison details shows correct value '1 added' for 'Study design cells'
        And The study version comparison details shows correct value '1 added' for 'Study visits'
        And The study version comparison details shows correct value '2 unchanged' for 'Study visits'
        And The study version comparison details shows correct value '1 added' for 'Study criteria'
        And The study version comparison details shows correct value '1 unchanged' for 'Study criteria'
        And The study version comparison details shows correct value '1 modified' for 'SoA groups'
        And The study version comparison details shows correct value '1 added' for 'Study activity groups'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity groups'
        And The study version comparison details shows correct value '1 added' for 'Study activity subgroups'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity subgroups'
        And The study version comparison details shows correct value '1 added' for 'Study activities'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activities'
        And The study version comparison details shows correct value '1 added' for 'Study activity instances'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity instances'
        And The study version comparison details shows correct value '1 added' for 'Study activity schedules'
        And The study version comparison details shows correct value '1 unchanged' for 'Study activity schedules'
        And The study version comparison details shows correct value '1 unchanged' for 'Preferred time unit'
        And The study version comparison details shows correct value '1 unchanged' for 'Preferred time unit (protocol SoA)'
        And The study version comparison details shows correct value '1 unchanged' for 'SoA preferences'
        And The study version comparison details shows correct value '17 added' for 'Relationships between study components'
        And The study version comparison details shows correct value '12 unchanged' for 'Relationships between study components'

    Scenario: [Compare Versions] User must be able to compare previous version to the latest one (only diff)
        And User selects newly created CDISC study
        And The page 'study_comparison' is opened for current study
        And User selects 'LOCKED, RELEASED' as Version A to compare from
        And User selects 'Current draft' as Version B to compare to
        And User turns on the show only differences switch
        And User clicks compare versions button
        Then The study versions comparison is loaded
        And The study version comparison summary shows correct value of '32 added' items
        And The study version comparison summary shows correct value of '1 removed' items
        And The study version comparison summary shows correct value of '3 modified' items
        And The study version comparison summary shows correct value of '0 recreated' items
        And The study version comparison summary do not show the unchanged items
        And The study version comparison details shows correct value '1 modified' for 'Study definition'
        And The study version comparison details shows correct value '1 removed' for 'Standard versions'
        And The study version comparison details shows correct value '1 added' for 'Study design class'
        And The study version comparison details shows correct value '2 added' for 'Study arms'
        And The study version comparison details do not show value of unchanged items for 'Study arms'
        And The study version comparison details shows correct value '1 added' for 'Study branch arms'
        And The study version comparison details shows correct value '1 added' for 'Study cohorts'
        And The study version comparison details shows correct value '1 added' for 'Study epochs'
        And The study version comparison details shows correct value '1 modified' for 'Study epochs'
        And The study version comparison details shows correct value '1 added' for 'Study elements'
        And The study version comparison details shows correct value '1 added' for 'Study design cells'
        And The study version comparison details shows correct value '1 added' for 'Study visits'
        And The study version comparison details do not show value of unchanged items for 'Study visits'
        And The study version comparison details shows correct value '1 added' for 'Study criteria'
        And The study version comparison details do not show value of unchanged items for 'Study criteria'
        And The study version comparison details shows correct value '1 modified' for 'SoA groups'
        And The study version comparison details shows correct value '1 added' for 'Study activity groups'
        And The study version comparison details do not show value of unchanged items for 'Study activity groups'
        And The study version comparison details shows correct value '1 added' for 'Study activity subgroups'
        And The study version comparison details do not show value of unchanged items for 'Study activity subgroups'
        And The study version comparison details shows correct value '1 added' for 'Study activities'
        And The study version comparison details do not show value of unchanged items for 'Study activities'
        And The study version comparison details shows correct value '1 added' for 'Study activity instances'
        And The study version comparison details do not show value of unchanged items for 'Study activity instances'
        And The study version comparison details shows correct value '1 added' for 'Study activity schedules'
        And The study version comparison details do not show value of unchanged items for 'Study activity schedules'
        And The study version comparison details do not show 'Preferred time unit' if nothing changed
        And The study version comparison details do not show 'Preferred time unit (protocol SoA)' if nothing changed
        And The study version comparison details do not show 'SoA preferences' if nothing changed
        And The study version comparison details shows correct value '17 added' for 'Relationships between study components'
        And The study version comparison details do not show value of unchanged items for 'Relationships between study components'