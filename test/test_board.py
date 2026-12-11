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

card = u.build_card(ok, now)
words = u.card_text(card)
assert card["type"] == u.CONTAINER and card["accent_color"] == 0x3BA55D
assert card["components"][0]["content"].endswith("All Systems Operational")
seps = [p for p in card["components"] if p["type"] == u.SEPARATOR]
assert [s["divider"] for s in seps] == [True, False]   # one line, then a gap above the footer
assert card["components"][-2] == u.GAP and card["components"][-1]["content"].startswith("-# Last updated")
assert "Claude on Cloud Platforms" not in words
assert words.count("operational") == 9
assert "operational\n\n" in words                 # a blank line between services
assert f"<t:{int(now.timestamp())}:R>" in words    # "x minutes ago" time
print(words); print()

bad = json.loads(json.dumps(ok))
bad["status"] = {"indicator": "major", "description": "Partial System Outage"}
bad["components"][4]["status"] = "partial_outage"
bad["components"][6]["status"] = "degraded_performance"
bad["incidents"] = [{"name": "Elevated errors for multiple models", "status": "investigating",
                     "shortlink": "https://stspg.io/example",
                     "incident_updates": [{"body": "We are investigating elevated errors. " * 20}]}]
card2 = u.build_card(bad, now)
words2 = u.card_text(card2)
assert card2["accent_color"] == 0xE67E22 and "partial outage" in words2
assert [p["type"] for p in card2["components"]].count(u.SEPARATOR) == 3
assert len(words2) < 4000 and len(card2["components"]) < 40
print(words2)

# many long incidents must still fit Discord's 4000 character limit
flood = json.loads(json.dumps(bad))
flood["incidents"] = bad["incidents"] * 12
assert len(u.card_text(u.build_card(flood, now))) < 4000
json.dumps({"flags": u.IS_COMPONENTS_V2, "components": [card2]})
print("\nOK")
