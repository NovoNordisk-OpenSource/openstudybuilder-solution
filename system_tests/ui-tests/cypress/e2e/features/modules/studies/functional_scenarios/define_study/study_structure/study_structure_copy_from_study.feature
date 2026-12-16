@REQ_ID:novo-osb-urs-manage-study-design-structure
Feature: Studies - Define Study - Study Structure - Copy from another study

    As a user, I want to verify that I can create a new study from an existing study in the Study List page and the data is copied correctly.

    Background: User must be logged in
        Given The user is logged in
        Given User selects study with id 'CDISC DEV-9856'
        And [API] Study vists uids are fetched for selected study
        When [API] Study visits in selected study are cleaned-up
        And [API] Get all Study Arms within selected study
        And [API] Delete all Study Arms within selected study
        And [API] Get all Study Branches within selected study
        And [API] Delete all Study Branches within selected study
        And [API] Get all Study Cohorts within selected study
        And [API] Delete all Study Cohorts within selected study
        And [API] Get all Study Elements within selected study
        And [API] Delete all Study Elements within selected study
        And [API] All epochs assigned to the selected study are fetched
        And [API] All epochs assigned to the selected study are deleted

    Scenario: [Test data] User must be able to create a study with fully defined structure to be used during study creation test
        Given User selects study with id 'CDISC DEV-9855'
        And [API] Study vists uids are fetched for selected study
        When [API] Study visits in selected study are cleaned-up
        And [API] Get all Study Branches within selected study
        And [API] Delete all Study Branches within selected study
        And [API] Get all Study Cohorts within selected study
        And [API] Delete all Study Cohorts within selected study
        And [API] Get all Study Elements within selected study
        And [API] Delete all Study Elements within selected study
        And [API] The epoch with type 'Pre Treatment' and subtype 'Run-in' exists in selected study
        And [API] Uid of study type 'Investigational Arm' is fetched
        And [API] The Study Arm with name 'Arm1' exists within selected study
        And [API] The Study Branch is created within selected study
        And [API] The Study Cohort is created within selected study
        And [API] Uids are fetched for element subtype 'Run-in'
        And [API] Element is created for the current study
        And [API] Link Study Element to Epoch and Study Arm within selected study
        And [API] Uids are fetched for element subtype 'Treatment'
        And [API] Element is created for the current study
        And [API] The static visit data is fetched
        And [API] The dynamic visit data is fetched: contact mode 'On Site Visit', time reference 'Global anchor visit', type 'Pre-screening', epoch 'Run-in'
        And [API] The visit with following attributes is created: isGlobalAnchor 1, visitWeek 0
        And [API] The visit with following attributes is created: isGlobalAnchor 0, visitWeek 1, minVisitWindow -1, maxVisitWindow 1

    Scenario: [Arms] User must be able to copy study arms
        Given User selects study with id 'CDISC DEV-9856'
        Given User intercepts the design class request
        And User intercepts the study arms list request
        Given The page 'study_structure/arms' is opened for current study
        Given User waits for the design class request
        And User waits for the study arms list request
        And The plus button is clicked
        And User checks option to select from studies
        And User selects study 'CDISC DEV-9855'
        And User continues to next step of study structure stepper
        And User clicks copy icon for arm with name 'Arm1'
        And Selected arm 'Arm1' is visible in the form table
        And User continues to next step of study structure stepper
        And The form is no longer available
        Then User searches for 'Arm1'

    Scenario: [Branches] User must be able to copy study branches
        Given User selects study with id 'CDISC DEV-9856'
        And [API] Uid of study type 'Investigational Arm' is fetched
        And [API] The Study Arm with name 'Arm2' exists within selected study
        Given The page 'study_structure/branches' is opened for current study
        And The plus button is clicked
        And User checks option to select from studies
        And User selects study 'CDISC DEV-9855'
        And User continues to next step of study structure stepper
        And User clicks copy icon for branch with arm name 'Arm1'
        And Selected branch 'Branch' is visible in the form table
        And User continues to next step of study structure stepper
        And The form is no longer available
        Then User searches for 'Arm1'
        Given The page 'study_structure/arms' is opened for current study
        Then User searches for 'Arm1'
        Then User searches for 'Arm2'

    Scenario: [Epochs] User must be able to copy study epochs
        Given User selects study with id 'CDISC DEV-9856'
        Given The page 'study_structure/epochs' is opened for current study
        And The plus button is clicked
        And User checks option to select from studies
        And User selects study 'CDISC DEV-9855'
        And User continues to next step of study structure stepper
        And User clicks copy icon for epoch with name 'Run-in'
        And Selected epoch 'Run-in' is visible in the form table
        And User continues to next step of study structure stepper
        And User continues to next step of study structure stepper
        And The form is no longer available
        Then User searches for 'Run-in'

    Scenario: [Elements] User must be able to copy study elements
        Given User selects study with id 'CDISC DEV-9856'
        Given The page 'study_structure/elements' is opened for current study
        And The plus button is clicked
        And User checks option to select from studies
        And User selects study 'CDISC DEV-9855'
        And User continues to next step of study structure stepper
        And User clicks copy icon for element with subtype name 'Run-in'
        And User clicks copy icon for element with subtype name 'Treatment'
        And Selected element connect to subtype 'Run-in' is visible in the form table
        And Selected element connect to subtype 'Treatment' is visible in the form table
        And User continues to next step of study structure stepper
        And The form is no longer available
        Then User searches for 'Run-in'
        Then User searches for 'Treatment'