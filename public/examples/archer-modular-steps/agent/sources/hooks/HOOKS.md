# Step checks

Validate input/schema.json before work. Run beforeWork checks in declared order. Perform the declared work, then validate output/schema.json and run afterWork. Any failed schema, command, timeout or ok:false blocks dependent steps. Empty arrays mean no extra script checks, not a bypass of schema validation or approvals. These checks are distinct from whole-run and provider tool hooks.
