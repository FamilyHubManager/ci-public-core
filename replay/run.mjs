import {readdirSync, readFileSync} from 'node:fs';
import {spawn} from 'node:child_process';
import {once} from 'node:events';

const queue = readdirSync('/cases').sort();
const total = queue.length;
let finished = 0, accepted = 0;
async function worker() {
  while (queue.length) {
    const cwd = '/cases/' + queue.pop();
    const file = readFileSync(cwd + '/entry','utf8');
    const child = spawn(process.execPath,['--test','--test-reporter=tap', file],
      {cwd, detached:true, stdio:['ignore','pipe','ignore']});
    let log = '', timeout = false;
    child.stdout.on('data', chunk => { if(log.length < 2000000) log += chunk; });
    const timer = setTimeout(() => {
      timeout = true;
      try {process.kill(-child.pid,'SIGKILL');} catch {}
    },45000);
    const [code] = await once(child,'close');
    clearTimeout(timer);
    finished++;
    const count = key => {
      const values = [...log.matchAll(new RegExp('^# ' + key + ' ([0-9]+)$','gm'))];
      return values.length === 1 ? Number(values[0][1]) : -1;
    };
    if (timeout || code !== 0 || count('tests') < 1 || count('pass') !== count('tests') ||
        ['skipped','todo','fail','cancelled'].some(key => count(key) !== 0) ||
        /❌|⚠|^not ok |# (SKIP|TODO)/m.test(log)) continue;
    console.log('REPLAY',process.version,process.getuid(),file,count('pass'));
    accepted++;
  }
}
await Promise.all([worker(),worker()]);
console.log('Complete',finished,total,accepted);
if (finished !== total || !accepted) process.exitCode = 1;
