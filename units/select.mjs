// Run from the root of the pinned public release with --experimental-vm-modules.
import { SourceTextModule } from 'node:vm';
import { readFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { posix } from 'node:path';
const result = {};
function add(name, inputs, execute = true, seen = new Set()) {
  if (!/^(?:[\w-]+\/)*[\w.-]+$/.test(name) || /plugin|^\.|\/\./i.test(name)) throw Error(name);
  const bytes = readFileSync(name);
  inputs[name] = createHash('sha256').update(bytes).digest('hex');
  if (!execute || seen.has(name)) return;
  seen.add(name);
  const code = bytes.toString();
  if (/\b(?:require|eval|Function|import|createRequire|process\.getBuiltinModule)\s*\(|\bprocess\.(?:env|binding|dlopen)|\.skip\b|\.todo\b/.test(code)) throw Error(name);
  for (const dep of new SourceTextModule(code).dependencySpecifiers) {
    if (/^(?:node:)?(?:assert(?:\/strict)?|test|crypto|util|url|path|os|buffer|events|string_decoder|stream|timers(?:\/promises)?)$/.test(dep)) continue;
    if (/^(?:node:)?fs(?:\/promises)?$/.test(dep)) {
      // These specific pinned tests use pure exports. The parser also
      // loads its alias table at module initialization.
      if (name === 'tracker-parse.mjs') {
        add('tracker-aliases.json', inputs, false);
        continue;
      }
      if (['lib/is-main-module.mjs', 'lib/output-names.mjs', 'verify-ats.mjs'].includes(name)) continue;
      if (!name.startsWith('tests/')) throw Error(name);
      const imports = [...code.matchAll(/import\s*\{\s*readFileSync,?\s*\}\s*from\s*['"]node:fs['"]/g)];
      if (imports.length !== 1 || code.split('node:fs').length !== 2) throw Error(name);
      const reads = [...code.matchAll(/\breadFileSync\s*\(\s*(?:join|resolve)\(\s*(?:ROOT|root|REPO_ROOT)\s*,\s*((?:['"][\w./-]+['"]\s*,?\s*)+)\)/g)];
      const urls = [...code.matchAll(/\breadFileSync\s*\(\s*new URL\(\s*['"](\.\.\/[\w./-]+)['"]\s*,\s*import\.meta\.url\s*\)/g)];
      for (const [, path] of urls) add(posix.join(posix.dirname(name), path), inputs, false);
      if (!reads.length && !urls.length || reads.length + urls.length !== code.split('readFileSync').length - 2) throw Error(name);
      for (const [, paths] of reads) add(posix.join(...Array.from(paths.matchAll(/['"]([\w./-]+)['"]/g), m => m[1])), inputs, false);
      continue;
    }
    if (!/^\.\.?\//.test(dep)) throw Error(name);
    const child = posix.join(posix.dirname(name), dep);
    add(child, inputs, true, seen);
  }
}
for (const name of readdirSync('tests').sort()) {
  if (!/^[\w-]+\.test\.mjs$/.test(name)) continue;
  const file = 'tests/' + name;
  const inputs = {};
  try { add(file, inputs); result[file] = inputs; } catch {}
}
console.log(JSON.stringify(result, null, 2));
