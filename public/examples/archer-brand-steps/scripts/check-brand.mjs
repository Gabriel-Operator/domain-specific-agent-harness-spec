import { readFileSync } from 'node:fs';
const value = JSON.parse(readFileSync(0,'utf8') || '{}');
const fail = message => { console.error(message); process.exit(2); };
if (!value.brand || !Object.keys(value.brand).length || !value.evidence || !Object.keys(value.evidence).length) fail('Brand and source evidence are required.');
console.log(JSON.stringify({ok:true}));
