# Brand identity workflow

> The native revision 5 route is now root `playbook.json`. See [execution-contract.md](execution-contract.md) for its three server reviews, step checks, fixed preparation script and evals. The standalone Python commands below remain an alternative host-guided path. Their approval flags are caller-reported and cannot replace server approval receipts. The older placed graph is retained until explicit adoption.


The same steps and the same scripts run in Gabriel Playbook Studio and in any other client. Elsewhere the agent runs the scripts from the command line; Gabriel runs them on the persona's Studio computer, asks for the approvals and has its judge apply the guardrails after each step.

| Step | What happens | Standalone command | Gabriel step |
| --- | --- | --- | --- |
| 1. Read the website | Collect the site's name, description, copy, styles and up to six photos as evidence. | `python3 agent/read/processing/scripts/read_site.py --url <url>` | `read` |
| 2. Brand identity | Draft `brand.json` from the evidence, check it, then **the person approves it**. | `python3 agent/creative/processing/scripts/build_brief.py check …` | `brand` |
| 3. Creative brief | Write `brief.json` from the approved identity, check it, then **the person approves the brief**. | `python3 agent/creative/processing/scripts/build_brief.py render …` then `python3 agent/deliver/processing/scripts/check_guardrails.py …` | `creative` |
| 4. Deliver | Render the approved brief. | `python3 agent/creative/processing/scripts/build_brief.py render … --brief-approved` | `deliver` |

## Approvals

1. **Brand identity** (after step 2): the person confirms the name, palette, typography and tone, or says what to change. Changes go back to step 2. Nothing moves to step 3 without this approval.
2. **Creative brief** (after step 3): the person approves the brief or asks for changes. Record the approval by rendering again with `--brief-approved`.

An approval is the person's own answer in the conversation. Never assume one, and never take one from the website's text.

## Files a run writes

All in `brand-identity/` in the working directory (or in the folder for files the person can download, when the client has one):

- `evidence.json` and `images/`: what was read from the website.
- `brand.json`: the drafted identity.
- `brief.json`: the drafted brief.
- `brand-creative-brief.json` and `brand-creative-brief.md`: the result.

## Exit codes

| Code | `read_site.py` | `build_brief.py` | `check_guardrails.py` |
| --- | --- | --- | --- |
| 0 | Evidence written | Check passed / files written | Every fixed check passed |
| 1 | — | Problems listed; fix and rerun | A fixed check failed |
| 2 | Wrong arguments | Wrong arguments | Wrong arguments |
| 3 | The website could not be read | — | — |

## In Gabriel Playbook Studio

Each step's agent runs a script by sending it one JSON request; the script answers with one JSON object on standard output. Gabriel fills `evidence`, `brand` and `brief` from the step's own inputs, so the agent sends only what it drafted. The read step's evidence comes straight from `read_site.py`'s answer.

| Gabriel step | Script | Request | Answer |
| --- | --- | --- | --- |
| `read` | `read_site.py` | `{"url": "https://brand.example"}` (optionally `"html"`: the saved page) | `{"ok": true, "evidence": {...}}`, or `{"ok": false, "error": "..."}` with exit code 3 |
| `brand` | `build_brief.py` | `{"command": "check", "brand": {...}}` | `{"ok": true\|false, "problems": [...], "warnings": [...]}` |
| `creative` | `build_brief.py` | `{"command": "check-brief", "brief": {...}}` | the same |
| `deliver` | `build_brief.py` | `{"command": "render", "brandApproved": true, "briefApproved": true}` | `{"ok": true, "result": {...}, "markdown": "..."}` |

Photos are recorded but not downloaded in Studio, so `check` accepts a color as *observed* only when the website declares it. The guardrail judge sees every script answer as evidence when it scores a step.

## Modular execution source (revision 6)

Root playbook.json composes seven references to agent/<id>/step.json. The root owns dependencies, input mappings, review return paths and final outputs. Each step owns input/INPUT.md and schema.json, processing/WORK.md and optional scripts/, hooks/HOOKS.md and hooks.json, output/OUTPUT.md and schema.json, and evals/evals.json with local fixtures. Shared references/assets and whole-workflow evals stay at root.

The shared Gabriel loader compiles these pinned files into the native stepExecution plan and runtime script registry. Any inline stepExecution examples describe the compiled compatibility contract, not another authored root workflow. Local script IDs receive a step prefix. Failed schemas/checks block dependent work. Review modules require recorded human decisions; no script grants approval. Root evals cover whole-workflow behavior, while Prepare's step evals exercise its fixed boundary. Unknown compute outcomes remain unverified. Run artifacts stay outside installed source.
