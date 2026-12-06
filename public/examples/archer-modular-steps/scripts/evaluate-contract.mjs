#!/usr/bin/env node
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { spawnSync } from 'node:child_process';
const root=join(dirname(fileURLToPath(import.meta.url)),'..');
const brief=JSON.parse(readFileSync(join(root,'evals/fixtures/checked-brief.json')));
const results=[];
function run(id,script,input,expected,inspect=()=>true) {
 const result=spawnSync(process.execPath,[join(root,script==='check-run'?'scripts/check-run.mjs':`agent/${({'check-url':'read','check-evidence':'read','check-brand':'brand','check-brief':'prepare','prepare-handoff':'prepare'})[script]}/processing/scripts/${script}.mjs`)],{input:JSON.stringify(input),encoding:'utf8',timeout:3000});
 let value; try{value=JSON.parse(result.stdout)}catch{}
 results.push({id,passed:result.status===expected && inspect(value),exit:result.status,error:result.error?.code || undefined});
}
run('valid-public-url','check-url',{url:'https://harbor-rye.example'},0,v=>v.ok===true);
run('missing-url-blocks','check-url',{},2);
run('credential-url-blocks','check-url',{url:'https://user:secret@example.com'},2);
run('non-http-blocks','check-url',{url:'file:///etc/hosts'},2);
run('missing-evidence-blocks','check-evidence',{source:{},evidence:{}},2);
run('missing-brand-blocks','check-brand',{evidence:{title:'Fixture'}},2);
run('complete-brief','check-brief',{brief},0,v=>v.ok===true);
run('missing-section-blocks','check-brief',{brief:{...brief,audience:''}},2);
run('deterministic-handoff','prepare-handoff',{brief},0,v=>JSON.stringify(v.brand_creative)===JSON.stringify(brief) && v.reviewSummary.includes(brief.positioning));
run('missing-handoff-blocks','prepare-handoff',{},2);
run('task-input-blocks','check-run',{input:{}},2);
run('task-output-blocks','check-run',{output:{}},2);
console.log(JSON.stringify({profile:'offline deterministic contract fixtures; no model or human approval claimed',passed:results.every(r=>r.passed),results},null,2));
process.exit(results.every(r=>r.passed)?0:2);
