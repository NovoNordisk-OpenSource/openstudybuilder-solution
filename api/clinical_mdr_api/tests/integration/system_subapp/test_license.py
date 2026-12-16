import re

from clinical_mdr_api.tests.utils.checks import (
    MARKDOWN_TEXT_CONTENT_TYPE,
    assert_response_content_type,
    assert_response_status_code,
)

COPYRIGHT_RE = re.compile(r"\bcopyright\b", re.IGNORECASE)
COMPANY_RE = re.compile(r"\bNovo Nordisk\b")


def test_license(api_client):
    response = api_client.request("GET", "/system/information/license.md")
    assert_response_status_code(response, 200)
    assert_response_content_type(response, MARKDOWN_TEXT_CONTENT_TYPE)
    assert len(response.text) > 10
    assert COPYRIGHT_RE.search(response.text)
    assert COMPANY_RE.search(response.text)
