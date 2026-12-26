# SIEM Event Correlator

[![Tests](https://github.com/Ykpern/siem-event-correlator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/siem-event-correlator/actions/workflows/tests.yml)

A security event stream often contains isolated records that are not useful until they are grouped into an incident candidate. This prototype demonstrates how transparent correlation rules can preserve evidence.

## How it works

The correlation rules group authentication records by account and check their sequence within a time window. The independent triage module sorts per-account timelines, links repeated failures to a later synthetic admin-login event and records evidence count and interval, without claiming a real compromise.

### Evidence-preserving incident triage

The defensive triage branch records synthetic account-level incident candidates and evidence; it does not classify a real compromise.

```mermaid
flowchart TD
    A["Synthetic account event stream"] --> B["Group and order by account and time"]
    B --> C{"Next event?"}
    C -->|No| K["Rank incident evidence counts"]
    C -->|Yes| D["Retain recent failure times"]
    D --> E{"Event is failed login?"}
    E -->|Yes| F["Append failure evidence"]
    F --> C
    E -->|No| G{"Admin-login event with at least three recent failures?"}
    G -->|No| C
    G -->|Yes| H["Record candidate and evidence interval"]
    H --> I["Clear consumed failure evidence"]
    I --> C
    K --> L["Incident and reviewed-account summary"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/siem-event-correlator.git
cd siem-event-correlator
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`events` contains a numeric time, user identifier and synthetic event type.

| Field | Shape in the fixture |
| --- | --- |
| `events` | array (5 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "events": [
    {
      "time": 1,
      "user": "a",
      "type": "failed_login"
    },
    {
      "time": 2,
      "user": "a",
      "type": "failed_login"
    },
    {
      "time": 3,
      "user": "a",
      "type": "failed_login"
    },
    {
      "time": 4,
      "user": "a",
      "type": "admin_login"
    },
    {
      "time": 5,
      "user": "b",
      "type": "admin_login"
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `priority_accounts` | Accounts prioritized by the core analysis | `["a"]` |
| `engineering_analysis.accounts_reviewed` | Number of distinct accounts | `2` |
| `engineering_analysis.total_evidence` | Events included in triage evidence | `4` |

The `engineering_analysis` section comes from `incident_triage.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Insert an unrelated account event and confirm which incident records actually change.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`correlation_rules.py`](correlation_rules.py) | Correlate candidate incidents. |
| [`incident_pipeline.py`](incident_pipeline.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`incident_triage.py`](incident_triage.py) | Build evidence triage records. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `incident_triage.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_incident_triage.py`](test_incident_triage.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['total_evidence'], 4)
self.assertEqual(report['incidents'][0]['user'], 'a')
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_correlation_rules.py
python test_incident_pipeline.py
python test_server.py
python test_incident_triage.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The rules are not tuned to real environments; false positives, clock synchronization and SIEM integrations would need separate work.
