import { readFileSync } from 'node:fs';
const value = JSON.parse(readFileSync(0,'utf8') || '{}');
const fail = message => { console.error(message); process.exit(2); };
if (!value.source || !value.evidence || !Object.keys(value.evidence).length) fail('Source evidence is missing.');
console.log(JSON.stringify({ok:true}));
