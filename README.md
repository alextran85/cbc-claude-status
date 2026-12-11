# Claude status board for Discord

Keeps one message in a Discord channel showing the live status of Claude
services, read from the public feed at https://status.claude.com.

A scheduled GitHub Actions workflow runs `update_status.py` every 30
minutes. The script edits the same webhook message in place, so the channel
always holds one current card instead of a stream of posts. The card is laid
out like the one in the official Claude Discord: a heading, a divider and one
spaced line per service.

This is an unofficial mirror run by the Claude Builder Club at UMD. The
source of truth is https://status.claude.com.

## Setup

1. In Discord, create a webhook in the channel that should hold the card.
2. In this repo, add the webhook address as an Actions secret named
   `DISCORD_WEBHOOK_URL`. Treat it like a password and never commit it.
3. Push any commit, or run the workflow once by hand (Actions > Claude
   status board > Run workflow). It posts the card.
4. Save the id of that Discord message in `message_id.txt` and push. The id
   is not a secret: without the webhook address it does nothing.

From then on every run edits that one message. Runs started by the timer
never post a new card, so the channel can't fill up by accident.

## Upkeep

- The timer runs every 30 minutes, on the hour and the half hour (GitHub
  can start it some minutes late). To change how often, edit the `cron` line in
  `.github/workflows/status.yml`.
- GitHub pauses scheduled workflows after 60 days without repo activity.
  Any commit, or pressing Enable on the workflow page, starts it again.
- If the card is deleted, empty `message_id.txt`, push, and repeat step 4.

## Test

    python3 test/test_board.py .
