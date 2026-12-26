# SIEM Event Correlator

A security event stream often contains isolated records that are not useful until they are grouped into an incident candidate. This prototype demonstrates how transparent correlation rules can preserve evidence.

[![Tests](https://github.com/Ykpern/siem-event-correlator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/siem-event-correlator/actions/workflows/tests.yml)

## From four events to a triage record

Account `a` has three failures followed by a synthetic admin-login event. Account `b` only has an admin login. The fixture prioritizes `a`, reviews both accounts and records four pieces of evidence for the correlated sequence.

| Evidence in report | Observed value |
| --- | --- |
| Accounts prioritized by the core analysis (`priority_accounts`) | `["a"]` |
| Number of distinct accounts (`engineering_analysis.accounts_reviewed`) | `2` |
| Events included in triage evidence (`engineering_analysis.total_evidence`) | `4` |

`events` contains a numeric time, user identifier and synthetic event type.

Input from [`examples/scenario.json`](examples/scenario.json):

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

## Correlation is not attribution

The correlation rules group authentication records by account and check their sequence within a time window. The independent triage module sorts per-account timelines, links repeated failures to a later synthetic admin-login event and records evidence count and interval, without claiming a real compromise.

Grouping and sorting records by account constrains what can be linked. Evidence count and timing explain why a rule fired; they do not establish compromise or intent.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`correlation_rules.py`](correlation_rules.py) | Correlate candidate incidents | `correlate` |
| [`incident_pipeline.py`](incident_pipeline.py) | Incident review queue (scenario orchestration) | `base_run`, `run` |
| [`incident_triage.py`](incident_triage.py) | Build evidence triage records | `analyze` |

## Boundaries of the checks

The rules are not tuned to real environments; false positives, clock synchronization and SIEM integrations would need separate work.

## Reproduce this review

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/siem-event-correlator.git
cd siem-event-correlator
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Verification and regression cases

[`test_incident_triage.py`](test_incident_triage.py) checks the sample invariants, including:

```python
self.assertEqual(report['total_evidence'], 4)
self.assertEqual(report['incidents'][0]['user'], 'a')
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_correlation_rules.py
python test_incident_pipeline.py
python test_server.py
python test_incident_triage.py
python test_client.py
python test_batch_runner.py
```

## Change a validation case

Insert an unrelated account event and confirm which incident records actually change.

<details>
<summary>Inspect a scenario locally — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
