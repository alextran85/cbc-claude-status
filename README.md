# Claude status board for Discord

Keeps one message in a Discord channel showing the live status of Claude
services, read from the public feed at https://status.claude.com.

A scheduled GitHub Actions workflow runs `update_status.py` every few
minutes. The script edits the same webhook message in place, so the channel
always holds one current card instead of a stream of posts.

This is an unofficial mirror run by the Claude Builder Club at UMD. The
source of truth is https://status.claude.com.

## Setup

1. In Discord, create a webhook in the channel that should hold the card.
2. In this repo, add the webhook address as an Actions secret named
   `DISCORD_WEBHOOK_URL`. Treat it like a password and never commit it.
3. Run the workflow once by hand (Actions > Claude status board > Run
   workflow). It posts the card and prints the message id in the log.
4. Save that id as an Actions variable named `DISCORD_MESSAGE_ID`.

From then on the timer edits that one message.

## Upkeep

- GitHub runs the timer about every 5 to 15 minutes.
- GitHub pauses scheduled workflows after 60 days without repo activity.
  Any commit, or pressing Enable on the workflow page, starts it again.
- If the card is deleted, clear `DISCORD_MESSAGE_ID` and repeat steps 3 and 4.

## Test

    python3 test/test_board.py .
