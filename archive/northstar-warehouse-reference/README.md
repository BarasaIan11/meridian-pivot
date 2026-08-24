# Archived: Northstar Retail Warehouse Polling Service

## Why this is here

This was built as the Day 3 "original spec" deliverable against the
scenario described in the initial course Overview document: Northstar
Retail Co., a live inventory sync service (poll a warehouse API every
5 minutes, cache stock, expose a query endpoint).

When the actual Day 4 Pivot Event handout arrived, it named a
different client entirely — **Solstice Events Co.**, an event
check-in kiosk with a synchronous badge-printer integration — with a
pivot to an async message-queue + webhook model. The real assignment
was for Solstice Events; Northstar Retail had been an illustrative
example in the overview doc, not the actual assigned client scenario.

## Status

Fully working and tested at time of archiving (see git history for
this code's original location at `src/polling/` and
`tests/mock_warehouse_server.py`). Kept here rather than deleted:

1. It's genuine, verified effort worth preserving.
2. Discovering and correcting this mismatch is itself real material
   for the Assignment 1 Learning & Blocker Journal — recognizing a
   wrong assumption about the client scenario and adapting is exactly
   the kind of adaptability this sprint is designed to surface.

## Not part of the graded Assignment 2 deliverable

The real original spec + pivot now live at `src/sync/` and
`src/webhook/`, built against the actual Solstice Events Pivot Event
handout.
