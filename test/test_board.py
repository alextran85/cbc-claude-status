import json, sys
from datetime import datetime, timezone
sys.path.insert(0, sys.argv[1])
import update_status as u

def comp(name, status="operational", group=False):
    return {"name": name, "status": status, "group": group, "only_show_if_degraded": False}

names = ["claude.ai", "Claude Platform on AWS", "Claude Console (platform.claude.com)",
         "Claude in Microsoft Foundry", "Claude API (api.anthropic.com)",
         "Claude Models on Google Cloud (Anthropic managed)", "Claude Code",
         "Claude Cowork", "Claude for Government"]
ok = {"components": [comp(n) for n in names] + [comp("Claude on Cloud Platforms", group=True)],
      "incidents": [], "scheduled_maintenances": [],
      "status": {"indicator": "none", "description": "All Systems Operational"}}
now = datetime(2026, 12, 11, 15, 0, tzinfo=timezone.utc)
e = u.build_embed(ok, now)
assert e["title"].endswith("All Systems Operational") and e["color"] == 0x3BA55D
assert "Claude on Cloud Platforms" not in e["description"]
assert e["description"].count("operational") == 9
print(e["title"]); print(e["description"]); print()

bad = json.loads(json.dumps(ok))
bad["status"] = {"indicator": "major", "description": "Partial System Outage"}
bad["components"][4]["status"] = "partial_outage"
bad["components"][6]["status"] = "degraded_performance"
bad["incidents"] = [{"name": "Elevated errors for multiple models", "status": "investigating",
                     "shortlink": "https://stspg.io/example",
                     "incident_updates": [{"body": "We are investigating elevated errors. " * 20}]}]
e2 = u.build_embed(bad, now)
assert e2["color"] == 0xE67E22 and "partial outage" in e2["description"]
assert len(e2["description"]) < 4096
print(e2["title"]); print(e2["description"])
json.dumps({"embeds": [e2]})
print("\nOK")
