import { readFileSync } from 'node:fs';
const value = JSON.parse(readFileSync(0,'utf8') || '{}');
const fail = message => { console.error(message); process.exit(2); };
let url; try { url = new URL(value.url); } catch { fail('Provide a public website URL.'); }
if (!['http:','https:'].includes(url.protocol) || url.username || url.password) fail('Use a public HTTP(S) URL without credentials.');
console.log(JSON.stringify({ok:true}));
