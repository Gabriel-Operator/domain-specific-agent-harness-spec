import { readFileSync } from 'node:fs';
const value = JSON.parse(
  readFileSync(0, 'utf8') || '{}');
const brief = value.brief;
const required = [
  'positioning', 'audience', 'creativeIdea',
  'visualDirection', 'messaging'
];
const missing = !brief || required.some(key =>
  brief[key] == null || !String(brief[key]).trim());
if (missing) {
  console.error('A required brief section is missing.');
  process.exit(2);
}
console.log(JSON.stringify({ ok: true }));
