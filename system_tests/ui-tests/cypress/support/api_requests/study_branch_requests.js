import { generateShortUniqueName } from "../helper_functions"
import { arm_uid } from "./study_arm_requests"
const { getShortUniqueId } = require("../../support/helper_functions");

export let branch_uid, branches_uids
const createBranchUrl = (studyUid) => `/studies/${studyUid}/study-branch-arms` 
const studyBranchUrl = (studyUid, branchUid) => `/studies/${studyUid}/study-branch-arms/${branchUid}` 
const studyBranchesUrl = (studyUid) => `/studies/${studyUid}/study-branch-arms?page_size=0&total_count=true&study_uid=${studyUid}`

Cypress.Commands.add('createBranch', (study_uid) => {
    cy.sendPostRequest(createBranchUrl(study_uid), createBranchBody(arm_uid)).then(response => branch_uid = response.body.branch_arm_uid)
})

Cypress.Commands.add('getBranchesUids', (studyUid) => {
    branches_uids = []
    cy.sendGetRequest(studyBranchesUrl(studyUid)).then(response => response.body.items.forEach(item => branches_uids.push(item.branch_arm_uid)))
})

Cypress.Commands.add('deleteBranches', (studyUid) => branches_uids.forEach(uid => cy.sendDeleteRequest(studyBranchUrl(studyUid, uid))))

const createBranchBody = (armUid) => {
    let branchName = `${generateShortUniqueName('Branch')}`
    return {
        "name": branchName,
        "short_name": branchName,
        "randomization_group": `Random${getShortUniqueId()}`,
        "code": `Code${getShortUniqueId()}`,
        "number_of_subjects": '10',
        "description": 'TestBranch',
        "arm_uid": armUid
    }
}
