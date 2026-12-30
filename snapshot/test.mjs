import {test} from 'node:test';
import assert from 'node:assert/strict';
import {passes} from './tap.mjs';

test('require one clean summary with positive counts', () => {
  const clean = '# tests 2\n# pass 2\n# fail 0\n# skipped 0\n# cancelled 0\n# todo 0\n';
  assert.equal(passes(clean), 2);
  for (const log of ['', clean+clean, clean.replace('pass 2','pass 1'),
    clean.replace('skipped 0','skipped 1'),clean.replace('todo 0','todo 1'),
    clean+'# SKIP',clean+'not ok 2',clean+'⚠',clean.replaceAll('2','0')]) {
    assert.equal(passes(log),0);
  }
});
