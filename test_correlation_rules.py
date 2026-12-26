from correlation_rules import correlate
f = [{'time': i, 'user': 'a', 'type': 'failed_login'} for i in range(3)]
assert len(correlate(f + [{'time': 4, 'user': 'a', 'type': 'admin_login'}])) == 1
assert correlate(f + [{'time': 400, 'user': 'a', 'type': 'admin_login'}]) == []
assert correlate(f + [{'time': 4, 'user': 'b', 'type': 'admin_login'}]) == []
print('Correlation tests passed')
