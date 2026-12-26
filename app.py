from collections import defaultdict, deque

def correlate(events, window=300, threshold=3):
    failures = defaultdict(deque)
    alerts = []
    for e in sorted(events, key=lambda x: x['time']):
        user = e['user']
        t = e['time']
        q = failures[user]
        while q and q[0] < t - window:
            q.popleft()
        if e['type'] == 'failed_login':
            q.append(t)
        elif e['type'] == 'admin_login' and len(q) >= threshold:
            alerts.append({'user': user, 'time': t, 'failures': len(q), 'severity': 'high'})
            q.clear()
    return alerts
if __name__ == '__main__':
    import json
    print(json.dumps(correlate([{'time': i, 'user': 'demo', 'type': 'failed_login'} for i in range(3)] + [{'time': 5, 'user': 'demo', 'type': 'admin_login'}]), indent=2))
