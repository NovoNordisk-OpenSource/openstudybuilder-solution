@REQ_ID:novo-osb-urs-view-study-definition-for-protocol
Feature: Studies - Define Study - Study Activities - Schedule of Activities - Protocol - Reordering

    As a system user,
    I want the system to ensure [Scenario],
    So that I can arrange protocol SoA rows without changing their hierarchy or detailed SoA order.

    Background: User is logged in and study has been selected
        Given The user is logged in
        And User selects study with id 'CDISC DEV-9914'

    Scenario: [Test data] Create protocol SoA data for reordering
        # Clean the selected study.
        And [API] All visit groups uids are fetched
        And [API] All visit groups are removed
        When [API] Study vists uids are fetched for selected study
        And [API] Study visits in selected study are cleaned-up
        And [API] All Activities fotnotes are deleted from selected study
        And [API] All Activities are deleted from selected study
        And [API] All epochs assigned to the selected study are fetched
        And [API] All epochs assigned to the selected study are deleted
        # Create an anchor and two visits for the activities.
        And The study visits uid array is cleared
        And [API] The epoch with type 'Pre Treatment' and subtype 'Run-in' exists in selected study
        And [API] The static visit data is fetched
        And [API] The dynamic visit data is fetched: contact mode 'On Site Visit', time reference 'Global anchor visit', type 'Pre-screening', epoch 'Run-in'
        And [API] The visit with following attributes is created: isGlobalAnchor 1, visitWeek 0
        And [API] The dynamic visit data is fetched: contact mode 'On Site Visit', time reference 'Global anchor visit', type 'Randomisation', epoch 'Run-in'
        And [API] The visit with following attributes is created: isGlobalAnchor 0, visitWeek 1
        And [API] The visit with following attributes is created: isGlobalAnchor 0, visitWeek 2
        And [API] Get SoA Group 'INFORMED CONSENT' id
        # Group A, subgroup A1.
        And [API] Activity group is created
        And [API] Activity group is approved
        And [API] Activity subgroup is created
        And [API] Activity subgroup is approved
        And [API] Activity with data collection set to 1 and 'GroupA_Subgroup1_Activity1' included in the name is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 0 in selected study
        And [API] Activity is assigned to the visit 1 in selected study
        # Group A, subgroup A2.
        And [API] Activity subgroup is created
        And [API] Activity subgroup is approved
        And [API] Activity with data collection set to 1 and 'GroupA_Subgroup2_Activity1' included in the name is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 0 in selected study
        # Group A, subgroup A3.
        And [API] Activity subgroup is created
        And [API] Activity subgroup is approved
        And [API] Activity with data collection set to 1 and 'GroupA_Subgroup3_Activity1' included in the name is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 0 in selected study
        # Group B, subgroup B1.
        And [API] Activity group is created
        And [API] Activity group is approved
        And [API] Activity subgroup is created
        And [API] Activity subgroup is approved
        And [API] Activity with data collection set to 1 and 'GroupB_Subgroup1_Activity1' included in the name is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 0 in selected study
        And [API] Activity with data collection set to 1 and 'GroupB_Subgroup1_Activity2' included in the name is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 1 in selected study
        And [API] Activity with data collection set to 1 and 'GroupB_Subgroup1_Activity3' included in the name is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 0 in selected study
        And [API] Activity with data collection set to 1 and 'GroupB_Subgroup1_Activity4' included in the name is created and approved
        And [API] Activity is added to the selected study
        And [API] Activity is assigned to the visit 0 in selected study

    Scenario: [Reordering] User must be able to enable reordering of protocol SoA
        Given [API] The protocol reordering fixture is loaded with group B activities 'hidden'
        When The page 'activities/soa' is opened for current study
        And User switches to the 'protocol' view
        Then Protocol SoA reordering handles are absent
        And Protocol SoA reordering is 'enabled'
        Then The 'manage-footnotes-button' button is not visible
        And Protocol SoA reordering handles match the fixture hierarchy
        When Protocol SoA reordering is 'disabled'
        Then Protocol SoA reordering handles are absent

    Scenario: [Reordering] User can reorder activity groups with their subgroups and hidden activities
        Given [API] The protocol reordering fixture is loaded with group B activities 'hidden'
        And The page 'activities/soa' is opened for current study
        And User switches to the 'protocol' view
        And Protocol SoA reordering is 'enabled'
        When The protocol row 'group A' is dragged onto 'group B'
        Then The protocol row order is saved and preserved after reload
        When The protocol row 'group A' is dragged onto 'group B'
        Then The protocol row order is saved and preserved after reload

    Scenario: [Reordering] User can reorder subgroups with their hidden activities
        Given [API] The protocol reordering fixture is loaded with group B activities 'hidden'
        And The page 'activities/soa' is opened for current study
        And User switches to the 'protocol' view
        And Protocol SoA reordering is 'enabled'
        When The protocol row 'subgroup A1' is dragged onto 'subgroup A3'
        Then The protocol row order is saved and preserved after reload

    Scenario: [Reordering] A subgroup dragged towards another group remains in its own group
        Given [API] The protocol reordering fixture is loaded with group B activities 'hidden'
        And The page 'activities/soa' is opened for current study
        And User switches to the 'protocol' view
        And Protocol SoA reordering is 'enabled'
        When A protocol subgroup is dragged towards the other group
        Then The protocol row order is saved and preserved after reload

    Scenario: [Reordering] User can reorder visible activities within their subgroup
        Given [API] The protocol reordering fixture is loaded with group B activities 'visible'
        And The page 'activities/soa' is opened for current study
        And User switches to the 'protocol' view
        And Protocol SoA reordering is 'enabled'
        When The protocol row 'activity B1' is dragged onto 'activity B4'
        Then The protocol row order is saved and preserved after reload

    Scenario: [Reordering] An activity dragged towards another subgroup remains in its own subgroup
        Given [API] The protocol reordering fixture is loaded with group B activities 'visible'
        And The page 'activities/soa' is opened for current study
        And User switches to the 'protocol' view
        And Protocol SoA reordering is 'enabled'
        When A protocol activity is dragged towards the other group
        Then The protocol row order is saved and preserved after reload

    Scenario: [Reordering] Reordering protocol SoA does not change detailed SoA order
        Given [API] The protocol reordering fixture is loaded with group B activities 'visible'
        And The detailed SoA activity order is recorded
        And The page 'activities/soa' is opened for current study
        And User switches to the 'protocol' view
        And Protocol SoA reordering is 'enabled'
        When The protocol row 'group A' is dragged onto 'group B'
        And The protocol row 'subgroup A1' is dragged onto 'subgroup A3'
        And The protocol row 'activity B1' is dragged onto 'activity B4'
        Then The detailed SoA activity order is unchanged
