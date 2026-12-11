"""Keep one message in a Discord channel showing the live Claude status.

Reads the public status feed at status.claude.com and edits a single
webhook message in place, like the board in the official Claude Discord.

Environment:
  DISCORD_WEBHOOK_URL  webhook of the channel (a secret, never commit it)
  DISCORD_MESSAGE_ID   optional, overrides the id saved in message_id.txt
  ALLOW_POST           "1" lets the script post a new board when no message
                       id is saved yet. The workflow sets it only for runs
                       started by a push or by hand, so the timer can never
                       post twice.

The id of the board message lives in message_id.txt next to this script.
It is not a secret: without the webhook address it does nothing.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

SUMMARY_URL = "https://status.claude.com/api/v2/summary.json"
PAGE_URL = "https://status.claude.com"

# overall indicator -> (emoji, embed color)
INDICATOR = {
    "none": ("\U0001F7E2", 0x3BA55D),
    "minor": ("\U0001F7E1", 0xF0B232),
    "major": ("\U0001F7E0", 0xE67E22),
    "critical": ("\U0001F534", 0xED4245),
    "maintenance": ("\U0001F535", 0x5865F2),
}
# component status -> (emoji, words)
COMPONENT = {
    "operational": ("\U0001F7E2", "operational"),
    "degraded_performance": ("\U0001F7E1", "degraded performance"),
    "partial_outage": ("\U0001F7E0", "partial outage"),
    "major_outage": ("\U0001F534", "major outage"),
    "under_maintenance": ("\U0001F535", "under maintenance"),
}


def build_embed(summary, now=None):
    now = now or datetime.now(timezone.utc)
    status = summary["status"]
    emoji, color = INDICATOR.get(status["indicator"], ("⚪", 0x99AAB5))

    lines = [f"For more information, visit [status.claude.com]({PAGE_URL})", ""]

    for inc in summary.get("incidents", []):
        latest = (inc.get("incident_updates") or [{}])[0]
        body = (latest.get("body") or "").strip()
        if len(body) > 300:
            body = body[:297] + "..."
        link = inc.get("shortlink") or PAGE_URL
        lines.append(f"**[{inc['name']}]({link})**")
        lines.append(f"{inc.get('status', '').replace('_', ' ').capitalize()}: {body}")
        lines.append("")

    for m in summary.get("scheduled_maintenances", []):
        link = m.get("shortlink") or PAGE_URL
        lines.append(f"\U0001F535 **Maintenance: [{m['name']}]({link})**")
        lines.append("")

    lines.append("**Components**")
    for comp in summary["components"]:
        if comp.get("group"):  # a group header, its members are listed on their own
            continue
        if comp.get("only_show_if_degraded") and comp["status"] == "operational":
            continue
        c_emoji, words = COMPONENT.get(comp["status"], ("⚪", comp["status"]))
        lines.append(f"{c_emoji} **{comp['name']}** — {words}")

    return {
        "title": f"{emoji} {status['description']}",
        "url": PAGE_URL,
        "description": "\n".join(lines)[:4096],
        "color": color,
        "footer": {"text": "Last updated · auto-updated from status.claude.com"},
        "timestamp": now.isoformat(),
    }


def http(method, url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Content-Type": "application/json",
        "User-Agent": "claude-status-board (Discord webhook)",
    })
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else {}


def saved_message_id():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "message_id.txt")
    try:
        with open(path, encoding="utf-8") as f:
            value = f.read().strip()
    except FileNotFoundError:
        return ""
    return value if value.isdigit() else ""


def main():
    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    message_id = os.environ.get("DISCORD_MESSAGE_ID", "").strip() or saved_message_id()
    if not webhook:
        print("DISCORD_WEBHOOK_URL is not set yet, nothing to do")
        return
    if not message_id and os.environ.get("ALLOW_POST", "") != "1":
        print("No message id saved yet. Push a commit or run the workflow "
              "by hand once to post the board, then save its id in "
              "message_id.txt.")
        return

    payload = {"embeds": [build_embed(http("GET", SUMMARY_URL))],
               "allowed_mentions": {"parse": []}}

    if message_id:
        http("PATCH", f"{webhook}/messages/{message_id}", payload)
        print("Board updated")
    else:
        payload["username"] = "Claude Status"
        msg = http("POST", f"{webhook}?wait=true", payload)
        print(f"Board posted. Save this id in message_id.txt: {msg['id']}")


if __name__ == "__main__":
    main()
