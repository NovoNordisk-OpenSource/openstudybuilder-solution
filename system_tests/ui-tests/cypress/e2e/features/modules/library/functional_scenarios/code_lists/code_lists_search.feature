@REQ_ID:novo-osb-urs-status-versioning-library-elements
Feature: Library - Code Lists - Search

	Background: User must be logged in
	        Given The user is logged in

	Scenario: [Catalogues][Search][Basic check] User must be able to use search functionality in the ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User searches for 'xyz' and confirms no results returned
                When User searches for 'Units' without checking the result
                Then More than one result is found

	Scenario: [Packages][Search][Basic check] User must be able to use search functionality in the ct packages page
                Given The '/library/ct_packages' page is opened
                When User searches for 'xyz' and confirms no results returned
                When User searches for 'Depression' without checking the result
                Then More than one result is found

	Scenario: [Sponsor][Search][Basic check]User must be able to use search functionality in the sponsor page
                Given The '/library/sponsor/All' page is opened
                When User searches for 'xyz' and confirms no results returned
                When User searches for 'Visit' without checking the result
                Then More than one result is found

	Scenario: [Terms][Search][Basic check] User must be able to use search functionality in the terms page
                Given The '/library/terms' page is opened
                When User searches for 'xxyyzz' and confirms no results returned
                When User searches for 'BMI' without checking the result
                Then More than one result is found

	Scenario: [Catalogues][Advanced search][Functions availability] User must be able to see all available functions of advanced search for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
                And User switches the whole words only switch on
                And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
                And Advanced search can be performed on 6 columns
                And Field 'Sponsor preferred name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Concept ID' is enabled for selection in advanced search
                And Field 'Code list name' is enabled for selection in advanced search
                And Field 'Submission value' is enabled for selection in advanced search
                And Field 'Definition' is enabled for selection in advanced search
                And User switches to fulltext mode of advanced search
                And Advanced search can be performed on 6 columns
                And User is presented with correct description of selected mode of advanced search - 'Finds close matches and tolerates typos, case-insensitive. Best matches first.'
                And Field 'Sponsor preferred name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Submission value' is enabled for selection in advanced search
                And Field 'Concept ID' is disabled for selection in advanced search
                And Field 'Code list name' is disabled for selection in advanced search
                And Field 'Definition' is disabled for selection in advanced search

        Scenario: [Catalogues][Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User types in search field value 'C100129'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Alzheime'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And More than one result is found
                And "Alzheimer's" value is visible in the table first row in column 'Sponsor preferred name'
                And "Alzheimer's" value is visible in the table first row in column 'NCI Preferred name'
                And User is presented with information that search is performed in 'Sponsor preferred name, NCI Preferred name'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And No results are present the table
                And User types in search field value 'Alzheimer'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And More than one result is found
                And "Alzheimer's" value is visible in the table first row in column 'Sponsor preferred name'
                And "Alzheimer's" value is visible in the table first row in column 'NCI Preferred name'

        Scenario: [Catalogues][Advanced search][Contains][Concept ID] User must be able to use advanced search contains option (Concept ID selection) for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Alzheimer'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'C10012'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And Only one row is present
                And "C100129" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'C10012'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'C100129'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And Only one row is present
                And "C100129" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'

        Scenario: [Catalogues][Advanced search][Contains][Code list name] User must be able to use advanced search contains option (Code list name selection) for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Code list name'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User waits for 1 seconds
                And User types in search field value 'C100133'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Questionnair'
                And User waits for the table
                And Column 'Code list name' which is used in advanced search is highlighted
                And More than one result is found 
                And "Questionnaire" value is visible in the table first row in column 'Code list name'
                And User is presented with information that search is performed in 'Code list name'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Code list name'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Questionnair'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Questionnaire'
                And User waits for the table
                And Column 'Code list name' which is used in advanced search is highlighted
                And More than one result is found 
                And "Questionnaire" value is visible in the table first row in column 'Code list name'
                And User is presented with information that search is performed in 'Code list name'

        Scenario: [Catalogues][Advanced search][Contains][Submission value] User must be able to use advanced search contains option (Submission value selection) for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Alzheimer'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'QSCA'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "QSCAT" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'QSCA'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'QSCAT'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "QSCAT" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'

        Scenario: [Catalogues][Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'QSCAT'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Questionnair'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And More than one result is found
                And "Questionnaire" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Questionnair'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'A grouping of observations within the Questionnaires domain'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "A grouping of observations within the Questionnaires domain." value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'

        Scenario: [Catalogues][Advanced search][Full-text][Default] User must be able to use advanced search full-text option (default column selection) for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User types in search field value 'C100129'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Alzhemer'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And More than one result is found
                And "Alzheimer's" value is visible in the table first row in column 'Sponsor preferred name'
                And "Alzheimer's" value is visible in the table first row in column 'NCI Preferred name'
                And User is presented with information that search is performed in 'Sponsor preferred name, NCI Preferred name'

        Scenario: [Catalogues][Advanced search][Full-text][Submission value] User must be able to use advanced search full-text option (Submission value selection) for ct catalogues page
                Given The '/library/ct_catalogues/All' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Alzheimer'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'QCSAT'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "QSCAT" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'

	Scenario: [Packages][Advanced search][Functions availability] User must be able to see all available functions of advanced search for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
                And User switches the whole words only switch on
                And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
                And Advanced search can be performed on 6 columns
                And Field 'Sponsor preferred name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Concept ID' is enabled for selection in advanced search
                And Field 'Code list name' is enabled for selection in advanced search
                And Field 'Submission value' is enabled for selection in advanced search
                And Field 'Definition' is enabled for selection in advanced search
                And User switches to fulltext mode of advanced search
                And Advanced search can be performed on 6 columns
                And User is presented with correct description of selected mode of advanced search - 'Finds close matches and tolerates typos, case-insensitive. Best matches first.'
                And Field 'Sponsor preferred name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Submission value' is enabled for selection in advanced search
                And Field 'Concept ID' is disabled for selection in advanced search
                And Field 'Code list name' is disabled for selection in advanced search
                And Field 'Definition' is disabled for selection in advanced search

        Scenario: [Packages][Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User types in search field value 'C124296'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Subjec'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Only one row is present
                And "Subject Trial Status" value is visible in the table first row in column 'Sponsor preferred name'
                And "Subject Trial Status" value is visible in the table first row in column 'NCI Preferred name'
                And User is presented with information that search is performed in 'Sponsor preferred name, NCI Preferred name'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And No results are present the table
                And User types in search field value 'Subject'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Only one row is present
                And "Subject Trial Status" value is visible in the table first row in column 'Sponsor preferred name'
                And "Subject Trial Status" value is visible in the table first row in column 'NCI Preferred name'

        Scenario: [Packages][Advanced search][Contains][Concept ID] User must be able to use advanced search contains option (Concept ID selection) for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Subject'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'C12429'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And Only one row is present
                And "C124296" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'C12429'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'C124296'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And Only one row is present
                And "C124296" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'

        Scenario: [Packages][Advanced search][Contains][Code list name] User must be able to use advanced search contains option (Code list name selection) for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Code list name'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User waits for 1 seconds
                And User types in search field value 'C124296'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Geriatri'
                And User waits for the table
                And Column 'Code list name' which is used in advanced search is highlighted
                And More than one result is found 
                And "Geriatric Depression Scale" value is visible in the table first row in column 'Code list name'
                And User is presented with information that search is performed in 'Code list name'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Code list name'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Geriatri'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Geriatric Depression'
                And User waits for the table
                And Column 'Code list name' which is used in advanced search is highlighted
                And More than one result is found 
                And "Geriatric Depression Scale" value is visible in the table first row in column 'Code list name'
                And User is presented with information that search is performed in 'Code list name'

        Scenario: [Packages][Advanced search][Contains][Submission value] User must be able to use advanced search contains option (Submission value selection) for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Geriatric'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'SBJTSTA'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "SBJTSTAT" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'SBJTSTA'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'SBJTSTAT'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "SBJTSTAT" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'

        Scenario: [Packages][Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'SBJTSTAT'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'subject in the tria'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "subject in the trial" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'subject in the tria'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'subject in the trial'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "subject in the trial" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'

        Scenario: [Packages][Advanced search][Full-text][Default] User must be able to use advanced search full-text option (default column selection) for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User types in search field value 'C124296'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Subject Status trail'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Only one row is present
                And "Subject Trial Status" value is visible in the table first row in column 'Sponsor preferred name'
                And "Subject Trial Status" value is visible in the table first row in column 'NCI Preferred name'
                And User is presented with information that search is performed in 'Sponsor preferred name, NCI Preferred name'

        Scenario: [Packages][Advanced search][Full-text][Submission value] User must be able to use advanced search full-text option (Submission value selection) for ct packages page
                Given The '/library/ct_packages' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Subject Trial Status'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'POOILNTS'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "POOLINT" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'

	Scenario: [Sponsor][Advanced search][Functions availability] User must be able to see all available functions of advanced search for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
                And User switches the whole words only switch on
                And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
                And Advanced search can be performed on 6 columns
                And Field 'Sponsor preferred name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Concept ID' is enabled for selection in advanced search
                And Field 'Code list name' is enabled for selection in advanced search
                And Field 'Submission value' is enabled for selection in advanced search
                And Field 'Definition' is enabled for selection in advanced search
                And User switches to fulltext mode of advanced search
                And Advanced search can be performed on 6 columns
                And User is presented with correct description of selected mode of advanced search - 'Finds close matches and tolerates typos, case-insensitive. Best matches first.'
                And Field 'Sponsor preferred name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Submission value' is enabled for selection in advanced search
                And Field 'Concept ID' is disabled for selection in advanced search
                And Field 'Code list name' is disabled for selection in advanced search
                And Field 'Definition' is disabled for selection in advanced search

        Scenario: [Sponsor][Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User types in search field value 'TIMEREF'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'VisitTyp'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Only one row is present
                And "VisitType" value is visible in the table first row in column 'Sponsor preferred name'
                And "Time Point Label" value is visible in the table first row in column 'NCI Preferred name'
                And User is presented with information that search is performed in 'Sponsor preferred name, NCI Preferred name'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And No results are present the table
                And User types in search field value 'Time Point Label'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Only one row is present
                And "VisitType" value is visible in the table first row in column 'Sponsor preferred name'
                And "Time Point Label" value is visible in the table first row in column 'NCI Preferred name'

        Scenario: [Sponsor][Advanced search][Contains][Concept ID] User must be able to use advanced search contains option (Concept ID selection) for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'VisitType'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'CTCodelist_00000'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And More than one result is found
                And "CTCodelist_000001" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'CTCodelist_00000'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'CTCodelist_000001'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And Only one row is present
                And "CTCodelist_000001" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'

        Scenario: [Sponsor][Advanced search][Contains][Code list name] User must be able to use advanced search contains option (Code list name selection) for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Code list name'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User waits for 1 seconds
                And User types in search field value 'C124296'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Repeating Visi'
                And User waits for the table
                And Column 'Code list name' which is used in advanced search is highlighted
                And Only one row is present 
                And "Repeating Visit" value is visible in the table first row in column 'Code list name'
                And User is presented with information that search is performed in 'Code list name'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Code list name'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Repeating Visi'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Repeating Visit'
                And User waits for the table
                And Column 'Code list name' which is used in advanced search is highlighted
                And Only one row is present
                And "Repeating Visit" value is visible in the table first row in column 'Code list name'
                And User is presented with information that search is performed in 'Code list name'

        Scenario: [Sponsor][Advanced search][Contains][Submission value] User must be able to use advanced search contains option (Submission value selection) for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Repeating Visit'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'REPEATING_V'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "REPEATING_VISIT_FREQUENCY" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'REPEATING_VISI'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'REPEATING_VISIT_FREQUENCY'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "REPEATING_VISIT_FREQUENCY" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'

        Scenario: [Sponsor][Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'REPEATING_VISIT_FREQUENCY'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'for repeating vis'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "Repeating frequency for repeating visits" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'for repeating vis'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'for repeating visits'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "Repeating frequency for repeating visits" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'

        Scenario: [Sponsor][Advanced search][Full-text][Default] User must be able to use advanced search full-text option (default column selection) for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User types in search field value 'UNITDIM'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Unist Diamension'
                And User waits for the table
                And Column 'Sponsor preferred name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Only one row is present
                And "Unit Dimension" value is visible in the table first row in column 'Sponsor preferred name'
                And "Unit Dimension" value is visible in the table first row in column 'NCI Preferred name'
                And User is presented with information that search is performed in 'Sponsor preferred name, NCI Preferred name'

        Scenario: [Sponsor][Advanced search][Full-text][Submission value] User must be able to use advanced search full-text option (submission value selection) for sponsor page
                Given The '/library/sponsor/All' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User selects to search in field 'Submission value'
                And User deselects to search in field 'Sponsor preferred name'
                And User deselects to search in field 'NCI Preferred name'
                And User types in search field value 'Unit Dimension'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'NUITDIMF'
                And User waits for the table
                And Column 'Submission value' which is used in advanced search is highlighted
                And Only one row is present
                And "UNITDIM" value is visible in the table first row in column 'Submission value'
                And User is presented with information that search is performed in 'Submission value'

	Scenario: [Terms][Advanced search][Functions availability] User must be able to see all available functions of advanced search for terms page
                Given The '/library/terms' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User is presented with correct description of selected mode of advanced search - 'Finds the text anywhere in the field, case-sensitive.'
                And User switches the whole words only switch on
                And User is presented with correct description of selected mode of advanced search - 'Finds the text as whole words only: "cell" does not match "cellular".' 
                And Advanced search can be performed on 5 columns
                And Field 'Sponsor name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Synonyms' is selected by default in advanced search
                And Field 'Concept ID' is enabled for selection in advanced search
                And Field 'Definition' is enabled for selection in advanced search
                And User switches to fulltext mode of advanced search
                And Advanced search can be performed on 5 columns
                And User is presented with correct description of selected mode of advanced search - 'Finds close matches and tolerates typos, case-insensitive. Best matches first.'
                And Field 'Sponsor name' is selected by default in advanced search
                And Field 'NCI Preferred name' is selected by default in advanced search
                And Field 'Synonyms' is selected by default in advanced search
                And Field 'Concept ID' is enabled for selection in advanced search
                And Field 'Definition' is enabled for selection in advanced search

        Scenario: [Terms][Advanced search][Contains][Default] User must be able to use advanced search contains option (default column selection) for terms page
                Given The '/library/terms' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User types in search field value 'TIMEREF'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'INHIBITIO'
                And User waits for the table
                And Column 'Sponsor name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Column 'Synonyms' which is used in advanced search is highlighted
                And More than one result is found
                And "INHIBITION" value is visible in the table first row in column 'Sponsor name'
                And "Percent Inhibition" value is visible in the table first row in column 'NCI Preferred name'
                And User is presented with information that search is performed in 'Sponsor name, NCI Preferred name, Synonyms'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And No results are present the table
                And User types in search field value 'Percent Inhibition'
                And User waits for the table
                And Column 'Sponsor name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Column 'Synonyms' which is used in advanced search is highlighted
                And Only one row is present 
                And "INHIBITION" value is visible in the table first row in column 'Sponsor name'
                And "Percent Inhibition" value is visible in the table first row in column 'NCI Preferred name'
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User waits for 1 seconds
                And User types in search field value 'ercent Weight per Volume'
                And User waits for the table
                And Column 'Sponsor name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Column 'Synonyms' which is used in advanced search is highlighted
                And Only one row is present 
                And "Percent Weight per Volume" value is visible in the table first row in column 'Synonyms'
                And User is presented with information that search is performed in 'Sponsor name, NCI Preferred name, Synonyms'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User types in search field value 'ercent Weight per Volume'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'Weight per Volume'
                And User waits for the table
                And Column 'Sponsor name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Column 'Synonyms' which is used in advanced search is highlighted
                And Only one row is present
                And "Percent Weight per Volume" value is visible in the table first row in column 'Synonyms'
                And User is presented with information that search is performed in 'Sponsor name, NCI Preferred name, Synonyms'

        Scenario: [Terms][Advanced search][Contains][Concept ID] User must be able to use advanced search contains option (Concept ID selection) for terms page
                Given The '/library/terms' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor name'
                And User deselects to search in field 'NCI Preferred name'
                And User deselects to search in field 'Synonyms'
                And User types in search field value 'INHIBITION'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'C11796'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And More than one result is found
                And "C117963" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor name'
                And User deselects to search in field 'NCI Preferred name'
                And User deselects to search in field 'Synonyms'
                And User types in search field value 'C11796'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'C117963'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And Only one row is present
                And "C117963" value is visible in the table first row in column 'Concept ID'
                And User is presented with information that search is performed in 'Concept ID'

        Scenario: [Terms][Advanced search][Contains][Definition] User must be able to use advanced search contains option (Definition selection) for terms page
                Given The '/library/terms' page is opened
                When User expands the advanced search options
                And User switches to contains mode of advanced search
                And User switches the whole words only switch off
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor name'
                And User deselects to search in field 'NCI Preferred name'
                And User deselects to search in field 'Synonyms'
                And User types in search field value 'C117963'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'ate of measured normal activity minus'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "The rate of measured normal activity minus inhibited" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'
                When User expands the advanced search options
                And User switches the whole words only switch on
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor name'
                And User deselects to search in field 'NCI Preferred name'
                And User deselects to search in field 'Synonyms'
                And User types in search field value 'he rate of measured normal activity minus'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'The rate of measured normal activity minus'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "The rate of measured normal activity minus" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'

        Scenario: [Terms][Advanced search][Full-text][Default] User must be able to use advanced search full-text option (default column selection) for terms page
                Given The '/library/terms' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User types in search field value 'C117963'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'ADCS-ADL - Pastime: Board Gamys and ccards'
                And User waits for the table
                And Column 'Sponsor name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Column 'Synonyms' which is used in advanced search is highlighted
                And More than one result is found
                And "ADCS-ADL - Pastime: Card or Board Games" value is visible in the table first row in column 'Sponsor name'
                And "ADCS-ADL - Pastime: Card or Board Games" value is visible in the table first row in column 'NCI Preferred name'
                And "ADL01-Pastime: Card or Board Games" value is visible in the table first row in column 'Synonyms'
                And User types in search field value 'Percent Waihgt par Volume'
                And User waits for the table
                And Column 'Sponsor name' which is used in advanced search is highlighted
                And Column 'NCI Preferred name' which is used in advanced search is highlighted
                And Column 'Synonyms' which is used in advanced search is highlighted
                And Only one row is present
                And "Percent Weight per Volume" value is visible in the table first row in column 'Synonyms'
                And User is presented with information that search is performed in 'Sponsor name, NCI Preferred name, Synonyms'

        Scenario: [Terms][Advanced search][Full-text][Concept ID] User must be able to use advanced search full-text option (Concept ID selection) for terms page
                Given The '/library/terms' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User selects to search in field 'Concept ID'
                And User deselects to search in field 'Sponsor name'
                And User deselects to search in field 'NCI Preferred name'
                And User deselects to search in field 'Synonyms'
                And User types in search field value 'INHIBITION'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'C11179632'
                And User waits for the table
                And Column 'Concept ID' which is used in advanced search is highlighted
                And More than one result is found
                And Table contains value 'C117963'
                And User is presented with information that search is performed in 'Concept ID'

        Scenario: [Terms][Advanced search][Full-text][Definition] User must be able to use advanced search full-text option (Definition selection) for terms page
                Given The '/library/terms' page is opened
                When User expands the advanced search options
                And User switches to fulltext mode of advanced search
                And User selects to search in field 'Definition'
                And User deselects to search in field 'Sponsor name'
                And User deselects to search in field 'NCI Preferred name'
                And User deselects to search in field 'Synonyms'
                And User types in search field value 'C117963'
                And User waits for the table
                And No results are present the table
                And User types in search field value 'The rates of maesured abnormal'
                And User waits for the table
                And Column 'Definition' which is used in advanced search is highlighted
                And Only one row is present
                And "The rate of measured normal activity minus inhibited" value is visible in the table first row in column 'Definition'
                And User is presented with information that search is performed in 'Definition'