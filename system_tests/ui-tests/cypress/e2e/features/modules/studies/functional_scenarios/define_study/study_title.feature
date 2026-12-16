@REQ_ID:novo-osb-urs-study-title
Feature: Studies - Define Study - Study Title

    As a user,
    I must be able to create and manage study title information for a study definition,
    with regards to:
    - add or edit the study title (max. 600 characters) and the mandatory short title (max. 300 characters)
    - copy the study title and short title from another study
    So that I can use this information in study documentation.

    Background: User is logged in and study has been selected
        Given The user is logged in
        And User selects study with id 'CDISC DEV-9876'

    @smoke_test
    Scenario: [Navigation] User must be able to navigate to the Study Title page
        Given The '/studies' page is opened
        When The 'Study Title' submenu is clicked in the 'Define Study' section
        Then The current URL is '/study_title'

    @smoke_test
    Scenario: [Create][Positive case] User must be able to add a new study title and short title
        Given The page 'study_title' is opened for current study
        When The 'Edit study title' button is clicked
        And The study title form is filled with new title and short title
        And Action is confirmed by clicking save
        Then The study selected has new title appended

    Scenario: [Actions][Edit] User must be able to copy the study title and short title from another study
        Given The page 'study_title' is opened for current study
        When The 'Edit study title' button is clicked
        And The study title and short title are copied from another study
        And Action is confirmed by clicking save
        Then The study selected has new title copied

    Scenario: [Online help] User must be able to read online help for the Study Title page
        Given The page 'study_title' is opened for current study
        And The online help button is clicked
        Then The online help panel shows 'Study Title' panel with content 'The title of the clinical study, corresponding to the title of the protocol.'

    Rule: Study title and short title have a maximum length
        The study title can have up to 600 characters, the short title up to 300.

        @manual_test
        Scenario: [Validation] User must not be able to enter a study title exceeding 600 characters
            Given The page 'study_title' is opened for current study
            When The 'Edit study title' button is clicked
            Then The study title field does not accept more than 600 characters

        @manual_test
        Scenario: [Validation] User must not be able to enter a short study title exceeding 300 characters
            Given The page 'study_title' is opened for current study
            When The 'Edit study title' button is clicked
            Then The short study title field does not accept more than 300 characters

    Rule: The short title is mandatory
        A study title cannot be saved without a short title.

        @manual_test
        Scenario: [Validation] User must not be able to save a study title without a short title
            Given The page 'study_title' is opened for current study
            When The 'Edit study title' button is clicked
            And The study title form is filled with a new title and an empty short title
            And Action is confirmed by clicking save
            Then Validation message 'This field is required' is displayed
