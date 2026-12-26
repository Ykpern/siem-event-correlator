"""Incident grouping and evidence-preserving severity escalation."""

from collections import defaultdict

def analyze(data):
    users=defaultdict(list)
    for row in data["events"]:
        users[row["user"]].append(row)
    incidents=[]
    for user,rows in sorted(users.items()):
        rows.sort(key=lambda x:x["time"])
        failures=[]
        for row in rows:
            failures=[t for t in failures if row["time"]-t<=300]
            if row["type"]=="failed_login":
                failures.append(row["time"])
            elif row["type"]=="admin_login" and len(failures)>=3:
                incidents.append({"user":user,"severity":"high","start":failures[0],
                                  "end":row["time"],"evidence_count":len(failures)+1})
                failures.clear()
    incidents.sort(key=lambda x:(-x["evidence_count"],x["user"]))
    return {"incidents":incidents,"accounts_reviewed":len(users),"total_evidence":sum(x["evidence_count"] for x in incidents)}
