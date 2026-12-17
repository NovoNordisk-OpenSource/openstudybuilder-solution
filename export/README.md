# Introduction 
This a small script that exports all defined studies from an OpenStudyBuilder instance. 
It connects to the api given by the API_BASE_URL environment variable.

# Usage

Python 3.14 and uv are prerequisites — see the
[root README](../README.md#prerequisites).

```sh
uv sync --group dev
cp .env.example .env           # then edit the values; poe loads .env automatically
uv run poe export
```

To export the list of studies without their contents:

```sh
uv run poe export-study-list
```

# Filtering on study number

It's possible to filter the output by including and/or excluding study numbers.
This is controlled via the `INCLUDE_STUDY_NUMBERS` and `EXCLUDE_STUDY_NUMBERS` environment variables.

This follows the following logic:
- Make a list of available studies.
- If `INCLUDE_STUDY_NUMBERS` is defined, remove the studies not on the include list.
- If `EXCLUDE_STUDY_NUMBERS` is defined, remove the studies on the exclude list.


# Output data
All output files are saved in json format to the subdirectory `output`.
The file names are the same as their corresponding endpoints, with slashes replaced by dots.

Example for unit definitions under concepts:

`/concepts/unit-definitions --> ./output/concepts.unit-definitions.json` 

Study epochs for study with uid "Study_000004":

`/studies/Study_000004/study-epochs --> ./output/studies.Study_000004.study-epochs.json`


# GitHub Actions workflow

Build validation is run via
[`.github/workflows/export-build.yml`](../.github/workflows/export-build.yml),
invoked by `pr-required-checks.yml` when a PR touches this component.

#  Authentication
Authentication is provided by the shared [osb_auth](../osb_auth/README.md)
package, so the export reads the same environment variables as the database
migrations. With none of them set, requests are sent without an
*Authorization* header. To use a token you already have, set
`STUDYBUILDER_API_TOKEN`; it is sent verbatim as the bearer token and takes
precedence over the methods below.

## Fetching an access token using a client secret
This supports [OAuth 2.0 client credentials flow with shared secret](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-client-creds-grant-flow#first-case-access-token-request-with-a-shared-secret).
Set `CLIENT_ID`, `CLIENT_SECRET`, `TOKEN_ENDPOINT` and `SCOPE` (see [`.env.example`](.env.example)).
If *CLIENT_ID* is set, the authentication routine is activated.

- **TOKEN_ENDPOINT** is the OAuth 2.0 token endpoint to fetch the access token from.
  Can be found in the OpenID Connect metadata document, or Azure Active Directory -> App registrations -> Endpoints.
- **SCOPE** is the scope to request at the authentication flow, and in case of the Microsoft Identity Platform,
  that is the application ID (in URI format) of the API and *.default*
  The main point here is that the OAuth authority should give back a valid access token.
- **CLIENT_ID** is the application id registered for this client application
- **CLIENT_SECRET** is one of the secret key values set up with the client application at the authority
The access token is fetched on the first request, included in each request as the *Authorization* header, and
fetched again shortly before it expires.

## Using interactive authentication
To enable single sign on, set `CLIENT_ID`, `AUTH_ENDPOINT`, `TOKEN_ENDPOINT` and `SCOPE`
(see [`.env.example`](.env.example)).
- **AUTH_ENDPOINT** is the OAuth 2.0 authorization endpoint to redirecting the user's browser to initiate the authorization code flow.
  Can be found in the OpenID Connect metadata document, or Azure Active Directory -> App registrations -> Endpoints.

The other parameters have the same meaning as
when using a [client secret](#fetching-an-access-token-using-a-client-secret)

When calling the first api endpoint, a browser window will open prompting the user to log in. The redirect goes to
`http://localhost:5000/`, which must be registered on the app registration. `offline_access` is added to *SCOPE*
automatically, so the token is refreshed without logging in again.

## Docker
The image needs the shared package as a second build context:
```shell
docker build --build-context osb_auth=../osb_auth .
```
`docker compose build` passes it already (see `compose.yaml`).

# TODO
- Add whatever parts that are missing in the exported data.
