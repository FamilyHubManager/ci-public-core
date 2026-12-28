// Discover candidates from the pinned public release only.
import { readdirSync, readFileSync } from 'node:fs';
const files = readdirSync('tests').filter(f => /^[\w-]+\.test\.mjs$/.test(f) && !/plugin/i.test(f))
  .map(f => 'tests/' + f).filter(f => {
    const source = readFileSync(f, 'utf8');
    return /from\s*['"]\.\/helpers\.mjs['"]/.test(source) &&
      !/child_process|\.skip\b|\.todo\b|node:test|process\.(?:env|argv|exit|cwd)|\b(?:execFile|spawn|run)\s*\(/.test(source);
  });
console.log(JSON.stringify(files));
