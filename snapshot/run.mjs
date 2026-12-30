import {passes} from './tap.mjs';
import {mkdtempSync, rmSync, readFileSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';

const queue = JSON.parse(readFileSync('/suites.json','utf8')).reverse();
const total = queue.length;
let finished = 0, accepted = 0;
async function worker() {
  while (queue.length) {
    const file = queue.pop();
    const scratch = mkdtempSync('/tmp/snapshot-');
    const child = spawn(process.execPath,['--test','--test-reporter=tap', file],
      {cwd:'/app', env:{...process.env,HOME:scratch,TMPDIR:scratch,CI:'true'},
        detached:true, stdio:['ignore','pipe','pipe']});
    let log = '', timeout = false;
    let truncated = false;
    child.stdout.setEncoding('utf8');
    child.stdout.on('data', chunk => {
      if (log.length + chunk.length > 2000000) truncated = true;
      if (!truncated) log += chunk;
    });
    let stderr = false;
    child.stderr.on('data', () => { stderr = true; });
    const timer = setTimeout(() => {
      timeout = true;
      try {process.kill(-child.pid,'SIGKILL');} catch {}
    },45000);
    const [code] = await once(child,'close');
    clearTimeout(timer);
    rmSync(scratch,{recursive:true,force:true});
    finished++;
    const n = passes(log);
    if (truncated || stderr || timeout || code !== 0 || !n) continue;
    console.log('SNAPSHOT',process.version,process.getuid(),file,n);
    accepted++;
  }
}
await Promise.all([worker(),worker()]);
console.log('Complete',finished,total,accepted);
if (finished !== total || !accepted) process.exitCode = 1;
