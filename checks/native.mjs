import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
const plan=JSON.parse(readFileSync(new URL('./manifest.json',import.meta.url)));
const [file]=process.argv.slice(2);
if (file) {
  if (!Object.hasOwn(plan,file)) throw Error('Unknown contract');
  const helper=await import(pathToFileURL(resolve('tests/helpers.mjs')));
  await import(pathToFileURL(resolve(file)));
  const {passed,failed,warnings}=helper.results();
  if(passed!==plan[file].passed || failed!==0 || warnings!==0) throw Error('Assertion count mismatch');
  console.log('verified '+file+' '+passed);
} else {
  for (const [name,{passed}] of Object.entries(plan)) {
    if(!/^tests\/[\w-]+\.test\.mjs$/.test(name) || !Number.isSafeInteger(passed) || passed<=0) throw Error('Invalid contract');
    const result=spawnSync(process.execPath,[new URL(import.meta.url).pathname,name],{timeout:30000,encoding:'utf8'});
    if (result.status!==0 || !result.stdout.split('\n').includes('verified '+name+' '+passed)) {
      throw Error('Native run failed for '+name+' '+result.stderr?.slice(0,600));
    }
    console.log('verified '+name+' '+passed);
  }
}
