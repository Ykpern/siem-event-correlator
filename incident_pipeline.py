"""Correlate authentication sessions and create incident summaries by account, including severity and which events triggered the rule."""
from collections import defaultdict
from correlation_rules import correlate

def base_run(data):
    events = data['events']
    incidents = correlate(events, data.get('window', 300), data.get('threshold', 3))
    accounts = defaultdict(lambda: {'attempts': 0, 'admin_logins': 0, 'alerts': 0})
    for e in events:
        accounts[e['user']]['attempts'] += e['type'] == 'failed_login'
        accounts[e['user']]['admin_logins'] += e['type'] == 'admin_login'
    for i in incidents:
        accounts[i['user']]['alerts'] += 1
    return {'incidents': incidents, 'accounts': dict(accounts), 'priority_accounts': sorted((u for u, v in accounts.items() if v['alerts']), key=lambda u: (-accounts[u]['alerts'], u))}


from incident_triage import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
