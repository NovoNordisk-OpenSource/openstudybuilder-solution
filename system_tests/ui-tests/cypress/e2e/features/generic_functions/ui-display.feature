@REQ_ID:novo-osb-urs-study-title
Feature: Studies - Define Study - Study Title - Special Characters

    As a user,
    I must be able to enter special characters (UTF-8) in the study title and see them displayed correctly,
    So that I can use this information in study documentation.

    Background: User is logged in the system
        Given The user is logged in

    Scenario: User must be able to enter special characters (UTF-8) in the study title and see them displayed
        Given User selects study with id 'CDISC DEV-9876'
        And The page 'study_title' is opened for current study
        When The 'Edit study title' button is clicked
        And The study title form is filled with UTF-8 charset in the title and a short title
        And Action is confirmed by clicking save
        Then The study title shows the UTF-8 charset correctly
