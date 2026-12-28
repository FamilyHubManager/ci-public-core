// Run only the assertion surface of a public source contract. The container
// provides isolation. The module linker records every permitted repository read.
import { createHash } from 'node:crypto';
import * as fs from 'node:fs';
import { readFileSync, realpathSync, lstatSync } from 'node:fs';
import { resolve, relative, dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { SourceTextModule, SyntheticModule, createContext } from 'node:vm';
import { isDeepStrictEqual } from 'node:util';

const root = realpathSync(process.cwd());
const helper = 'tests/helpers.mjs';
function contract(file) {
  const inputs = new Map(), modules = new Map();
  let denied = false;
  function reject() { denied = true; throw Error('Unsupported input'); }
  function record(path, ...args) {
    const absolute = resolve(path instanceof URL ? fileURLToPath(path) : path);
    const key = relative(root,absolute).replaceAll('\\','/');
    if (!/^[\w.-]+(?:\/[\w.-]+)*$/.test(key) ||
        /(?:^|\/)\.{1,2}(?:\/|$)|plugin|(?:^|\/)\.git(?:\/|$)/i.test(key)) reject();
    try {
      if (realpathSync(absolute)!==absolute || !lstatSync(absolute).isFile()) reject();
      const bytes=readFileSync(absolute);
      inputs.set(key,createHash('sha256').update(bytes).digest('hex'));
      return args.length ? readFileSync(absolute,...args) : bytes;
    } catch { reject(); }
  }
  const context=createContext({console:{log(){},warn(){},error(){}},URL,URLSearchParams,Buffer,
    TextDecoder,TextEncoder,structuredClone,Date,RegExp,Intl});
  function builtin(name, value) {
    const keys = [...new Set([...Object.keys(value),'default'])];
    return new SyntheticModule(keys,function(){
      for(const k of keys) this.setExport(k,k==='default'?value.default??value:value[k]);
    }, {context,identifier:name});
  }
  async function link(specifier, parent) {
    const name=specifier.replace(/^node:/,'');
    if (['os','child_process','net','fs/promises'].includes(name)) {
      const original=await import('node:'+name);
      return builtin(name,Object.fromEntries(Object.keys(original).filter(k=>k!=='default').map(k=>[k,reject])));
    }
    if (name==='fs') {
      const facade=Object.fromEntries(Object.keys(fs).filter(k=>k!=='default').map(k=>[k,reject]));
      return builtin(name,{...facade,readFileSync:record,existsSync:path=>{record(path);return true;}});
    }
    if (['path','url','assert','assert/strict','crypto','util','buffer'].includes(name))
      return builtin(name,await import('node:'+name));
    if (!/^(?:\.\.?\/|file:)/.test(specifier)) {denied=true;throw Error('Unsupported '+specifier);}
    const url=new URL(specifier,parent.identifier);
    if(url.protocol!=='file:' || url.search || url.hash) reject();
    return load(fileURLToPath(url));
  }
  function load(path) {
    const id=pathToFileURL(path).href;
    if(modules.has(id)) return modules.get(id);
    const key=relative(root,path).replaceAll('\\','/');
    if (!key.endsWith('.mjs')) reject();
    let code=record(path,'utf8');
    if(key===helper) {
      // Preserve the actual public assertion bodies. Failures are checked
      // before returning any result, including failures caught by a suite.
      const lines=code.split('\n').filter(l=>/^export function (?:pass|fail|warn|results)\(|^export const ROOT =/.test(l));
      if(lines.length!==5) reject();
      code="import {join} from 'node:path'; const __dirname="+JSON.stringify(dirname(path))+
        ";let passed=0,failed=0,warnings=0,currentSuite=null;function recordFailure(){}\n"+lines.join('\n');
    }
    const mod=new SourceTextModule(code,{context,identifier:id,
      initializeImportMeta(meta) {meta.url=id;meta.dirname=dirname(path);meta.filename=path;},
      async importModuleDynamically(spec,ref) {
        const child=await link(spec,ref);
        if(child.status==='unlinked') await child.link(link);
        await child.evaluate({timeout:3000});
        return child;
      }});
    modules.set(id,mod);
    return mod;
  }
  return async()=>{
    const test=load(join(root,file));
    await test.link(link);
    await test.evaluate({timeout:3000});
    const {passed,failed,warnings}=load(join(root,helper)).namespace.results();
    if(denied || !Number.isSafeInteger(passed) || passed<1 || failed!==0 || warnings!==0) reject();
    return {passed,inputs:Object.fromEntries([...inputs].sort())};
  };
}

const candidate=process.argv.includes('--discover');
const manifest=JSON.parse(readFileSync(process.argv[2],'utf8'));
const results={};
for(const file of candidate?manifest:Object.keys(manifest)){
  if(!/^tests\/[\w-]+\.test\.mjs$/.test(file)) throw Error('Invalid test');
  try {
    results[file]=await contract(file)();
    if(!candidate && !isDeepStrictEqual(results[file],manifest[file])) throw Error('Contract mismatch');
  } catch(e) {
    if(!candidate) throw Error('Contract failed: '+file,{cause:e});
  }
}
if(!candidate && !Object.keys(results).length) throw Error('Empty manifest');
if(candidate) console.log(JSON.stringify(results,null,2));
else console.log('Verified suites',Object.keys(results).length,'assertions',Object.values(results).reduce((n,r)=>n+r.passed,0));
