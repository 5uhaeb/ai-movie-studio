---
name: film-plan
description: Plan an animated short from a film brief.
disable-model-invocation: true
---

Read the selected project and CLAUDE.md. Use the request below to write production/brief.md, screenplay.md, characters.md, style.md and shot-notes.md. Default to a 15–30 second proof of concept if no runtime is given. Make original characters and a coherent story. Include shot IDs, durations, action, framing, camera movement and continuity constraints. Update movie.json to match, preserving existing approved assets unless asked to replace them. Do not call generation services. Validate the manifest and update checkpoint.md with remaining decisions.

User request / project path: $ARGUMENTS
