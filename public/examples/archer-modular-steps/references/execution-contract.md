# Executable Steps profile

The native root playbook is the source of truth. Agent Skills itself standardizes the instruction package, not this executable JSON. MCP exposes tools; Gabriel enforces the workflow behind those tools.

A step receives mapped input → input schema → beforeWork scripts → main work (AI, source reader, review or authored script) → output schema → afterWork scripts → acceptance → dependent work. Checks require JSON `{ "ok": true }` plus exit zero. A check cannot approve a person’s decision or undo an external effect.

Whole-run hooks run before the playbook and after its final result. Provider tool hooks depend on that provider. Required malformed hooks fail closed. Runtime script attempts and evidence retain IDs; completed attempts are reused on resume, uncertain attempts require reconciliation. A revised step increments its review iteration and checks run again.

Source permission, identity confirmation and brief approval are separate. Approved records the exact current values and authorized actor. Changes returns to the declared revision target; stale approval fingerprints cannot be reused. Stop cancels future dispatch; it cannot roll back effects already made. A model saying yes is not an approval.

`evals/evals.json` contains behavioral cases for an agent and human judge. It does not claim those assertions passed. `node scripts/evaluate-contract.mjs` runs bounded offline fixtures for the deterministic scripts, writes a JSON report, and exits nonzero on any failure. Server integration tests separately exercise actual approval persistence, revisions, stale decisions, cancellation and scoped feedback. Run evaluation scores a completed attempt; feedback may guide a later scoped run. Improvements require a reviewed package revision and new evals, never automatic approval.

Keep fixtures in evals/fixtures. Store run outputs outside the installed skill. The deterministic handoff produces a review summary, while AI interpretation can vary; schemas, mappings and review transitions still follow fixed code. A pinned cached script is a candidate until it has been reviewed and tested.

## Modular execution source (revision 6)

Root playbook.json composes seven references to agent/<id>/step.json. The root owns dependencies, input mappings, review return paths and final outputs. Each step owns input/INPUT.md and schema.json, processing/WORK.md and optional scripts/, hooks/HOOKS.md and hooks.json, output/OUTPUT.md and schema.json, and evals/evals.json with local fixtures. Shared references/assets and whole-workflow evals stay at root.

The shared Gabriel loader compiles these pinned files into the native stepExecution plan and runtime script registry. Any inline stepExecution examples describe the compiled compatibility contract, not another authored root workflow. Local script IDs receive a step prefix. Failed schemas/checks block dependent work. Review modules require recorded human decisions; no script grants approval. Root evals cover whole-workflow behavior, while Prepare's step evals exercise its fixed boundary. Unknown compute outcomes remain unverified. Run artifacts stay outside installed source.
