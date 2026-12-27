---
id: 261227-rbl
description: Plan the UI redesign and implement only the project dashboard
---

Keep the v2 roadmap and Phase 7 untouched. Work inline on the current branch. The user wants a working project dashboard and a review point before other screens change. Use the four supplied mockups and brief as design input.

1. Document the sequence, acceptance criteria and decisions in `docs/design/ui-redesign-plan.md`. Check the dashboard responses, history comparisons and triage ordering. Separate proposed backend work in `docs/design/backend-recommendations.md`. Done when the plan has a clear review boundary and no backend requirement for this increment.
2. Change only the local HTML, CSS and JS under `chainpulse/web`. Build a responsive project overview, stable recommendation, comparison links, filtered version groups and evidence drawer. Preserve the entry points and behavior of history, coverage, scan and watchlist. Check syntax and inspect the demo and saved Example lockfile using the existing Python server.
3. Add focused offline browser regression coverage, capture desktop and phone previews and run the Python suite. Verify keyboard control, grouping and search, comparisons, uncertain states, uploads in a disposable workspace, and navigation. Record results and any limitations. Stop for review.
