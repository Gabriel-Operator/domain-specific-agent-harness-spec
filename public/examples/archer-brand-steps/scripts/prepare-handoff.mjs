import { readFileSync } from 'node:fs';
const value = JSON.parse(readFileSync(0,'utf8') || '{}');
const fail = message => { console.error(message); process.exit(2); };
const brief=value.brief;
if (!brief || !Object.keys(brief).length) fail('A checked brief is required.');
const reviewSummary = ['Brand brief for review',...['positioning','audience','creativeIdea','visualDirection','messaging'].map(key=>key+': '+(typeof brief[key]==='string'?brief[key]:JSON.stringify(brief[key])))].join('\n');
console.log(JSON.stringify({brand_creative:brief,reviewSummary}));
