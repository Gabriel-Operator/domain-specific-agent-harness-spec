import { readFileSync } from 'node:fs';
const value = JSON.parse(readFileSync(0,'utf8') || '{}');
const fail = message => { console.error(message); process.exit(2); };
if (value.input && !value.input.url) fail('Missing website URL.');
if (value.output && !value.output.brand_creative) fail('Missing delivered brief.');
console.log(JSON.stringify({ok:true}));
