---
description: Build, update or fix the In the Hunt page (animated routes to the playoffs)
argument-hint: "[week] [what to change, e.g. new scene for Conor, funnier, add Jack and Gorvel]"
---

Build the In the Hunt page with the `in-the-hunt` skill. The `bnr-hunt-builder` agent builds it.

Arguments: $ARGUMENTS

- A number in the arguments is the week. With none, use the newest week page.
- Anything else is the editor's request: list each part of it and give each one visible space.
- If the week isn't the last regular-season week, or nobody is left in the hunt, stop and ask the
  editor what the page should be.
- Write or approve the copy yourself. Then have the agent build the page, run every gate in the
  skill, and run the `bnr-fact-checker` agent on the page.
- Link the page from the week page and `index.html`. Push, and reply with the URL and what each
  card shows.
