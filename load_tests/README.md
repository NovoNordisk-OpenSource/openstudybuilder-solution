# Introduction 
Simple load testing tool for the OpenStudyBuilder API, based on [Locust](https://locust.io).

# Getting Started

## Installation

Python 3.14 and uv are prerequisites — see the
[root README](../README.md#prerequisites).

```sh
uv sync --group dev
cp .env.example .env           # then edit the values; poe loads .env automatically
```

# Execution
1. Run `uv run poe load-test-ui` to start [locust web interface](http://localhost:8089/) on your machine.

   Specify number of users, test duration and other parameters for load tests in this web interface. 

   **OR**

1. Run `uv run poe load-test-cl` to execute load tests in command-line mode.

   Without changing the parameters, this command will run load tests for 1 minute with 10 concurrent users.
   
   Complete list of command-line options that can be specified can be seen [here](https://docs.locust.io/en/stable/running-without-web-ui.html).

## Environment Variables
By default, load tests will target an API instance running on http://localhost:8000 and assume that authentication is turned off.

It is possible to modify the behavior by setting non-default values for the environment variables
documented in [`.env.example`](.env.example). Copy it to `.env` in the project root, which poe loads automatically.
`DATABASE_URL` is required, all other variables have defaults.

## Endpoints Under Test
List of all GET endpoints that are being tested is defined in the `tests/endpoints.py` file. 

During load test execution, endpoints are randomly picked from this list, and required path/query parameter values are replaced with values defined by corresponding environment variables.

# Load Test Pipeline
Apart from being able to run load tests from a local machine, there was also a Load Tests pipeline (ADO, retired — to be re-authored as a GitHub Actions workflow) that could execute load tests against a chosen target environment. After running load tests for the specified number of minutes, the pipeline published two types of reports:
- csv reports with detailed performance statistics of tested endpoints (including any potentially failing endpoints) 

- a JUnit xml report giving a short summary of median response times for all tested endpoints. Endpoints slower than the specified `PERFORMANCE_THRESHOLD` value will be marked as failed test cases.