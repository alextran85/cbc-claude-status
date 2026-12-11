"""Keep one message in a Discord channel showing the live Claude status.

Reads the public status feed at status.claude.com and edits a single
webhook message in place, laid out like the board in the official Claude
Discord: a heading, a divider and one spaced line per service.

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
import urllib.error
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


IS_COMPONENTS_V2 = 1 << 15   # message flag: the message is built from components
TEXT, SEPARATOR, CONTAINER = 10, 14, 17   # Discord component types
TEXT_LIMIT = 3800            # Discord allows 4000 characters of text per message


# A line across the card with roomy gaps above and below it, and an empty
# gap with no line. Sizes follow the board in the official Claude Discord.
DIVIDER = {"type": SEPARATOR, "divider": True, "spacing": 2}
GAP = {"type": SEPARATOR, "divider": False, "spacing": 1}


def text(content):
    return {"type": TEXT, "content": content}


def build_card(summary, now=None):
    """Build the card: a container with a heading, a divider, the incidents,
    one spaced line per service and a small "last updated" line."""
    now = now or datetime.now(timezone.utc)
    status = summary["status"]
    emoji, color = INDICATOR.get(status["indicator"], ("\u26AA", 0x99AAB5))

    parts = [
        text(f"# {emoji} {status['description']}"),
        text(f"For more information, visit\n**[status.claude.com]({PAGE_URL})**"),
        DIVIDER,
    ]

    news = []
    for inc in summary.get("incidents", []):
        latest = (inc.get("incident_updates") or [{}])[0]
        body = (latest.get("body") or "").strip()
        if len(body) > 300:
            body = body[:297] + "..."
        link = inc.get("shortlink") or PAGE_URL
        state = inc.get("status", "").replace("_", " ").capitalize()
        news.append(f"**[{inc['name']}]({link})**\n{state}: {body}")
    for m in summary.get("scheduled_maintenances", []):
        link = m.get("shortlink") or PAGE_URL
        news.append(f"\U0001F535 **Maintenance: [{m['name']}]({link})**")
    if news:
        parts.append(text("\n\n".join(news)[:1500]))
        parts.append(DIVIDER)

    rows = []
    for comp in summary["components"]:
        if comp.get("group"):  # a group header, its members are listed on their own
            continue
        if comp.get("only_show_if_degraded") and comp["status"] == "operational":
            continue
        c_emoji, words = COMPONENT.get(comp["status"], ("\u26AA", comp["status"]))
        rows.append(f"{c_emoji} **{comp['name']}** \u2014 {words}")
    used = sum(len(p.get("content", "")) for p in parts)
    services = "## Components\n" + "\n\n".join(rows)
    parts.append(text(services[:TEXT_LIMIT - used - 100]))

    parts.append(GAP)
    parts.append(text(f"-# Last updated <t:{int(now.timestamp())}:R> "
                      "\u00B7 auto-updated from status.claude.com"))

    return {"type": CONTAINER, "accent_color": color, "components": parts}


def card_text(card):
    """All the words on a card, for tests and logs."""
    return "\n".join(p["content"] for p in card["components"] if p["type"] == TEXT)


def http(method, url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Content-Type": "application/json",
        "User-Agent": "claude-status-board (Discord webhook)",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        # Show the server's reason. Never print the url: the webhook address is a secret.
        detail = err.read().decode("utf-8", "replace")[:1000]
        sys.exit(f"{method} failed with HTTP {err.code}: {detail}")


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

    # The card is built from components, which a plain channel webhook may
    # send when with_components is on. Clearing content and embeds lets an
    # older embed-style card be switched over in place.
    payload = {"flags": IS_COMPONENTS_V2,
               "components": [build_card(http("GET", SUMMARY_URL))],
               "content": None, "embeds": [],
               "allowed_mentions": {"parse": []}}

    if message_id:
        http("PATCH", f"{webhook}/messages/{message_id}?with_components=true", payload)
        print("Board updated")
    else:
        post = {"flags": payload["flags"], "components": payload["components"],
                "allowed_mentions": payload["allowed_mentions"],
                "username": "Claude Status"}
        msg = http("POST", f"{webhook}?wait=true&with_components=true", post)
        print(f"Board posted. Save this id in message_id.txt: {msg['id']}")


if __name__ == "__main__":
    main()
