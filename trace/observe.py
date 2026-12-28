"""Observe a pinned public snapshot only. Never publish test output or trace contents."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import tempfile


def dependencies(lines):
    found = set()
    for line in lines:
        if '/app' not in line:
            continue
        if 'getdents64(' in line and '</app' in line:
            return None
        # strace -yy resolves successful file descriptors even after chdir.
        for path in re.findall(r'</app/([^>]+)>', line):
            if not re.fullmatch(r'[\w./@+-]+', path) or 'plugin' in path.lower() or path.startswith('.git/'):
                return None
            if 'node_modules/' in path:
                return None
            if Path(path).is_file():
                found.add(path)
        if 'ENOENT' in line:
            for path in re.findall(r'"/app/([^"]+)"', line):
                if not re.fullmatch(r'[\w./@+-]+', path) or 'plugin' in path.lower():
                    return None
                if Path(path).exists():
                    return None
                found.add('!' + path)
    return sorted(found)


def observe(test):
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp, 'calls')
        try:
            p = subprocess.run(['timeout','35','strace','-qq','-f','-yy','-s','512',
                '-e','trace=%file,getdents64','-o',str(log),'node','--test',
                '--test-reporter=tap','--test-concurrency=1',test],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45,
                env={**os.environ,'TMPDIR':tmp})
            if p.returncode or log.stat().st_size > 32*1024*1024:
                return None
            if not re.search(rb'^# pass [1-9]\d*$',p.stdout,re.M) or any(
                p.stdout.count(b'# '+key+b' 0\n') != 1 for key in (b'skipped',b'todo',b'fail',b'cancelled')):
                return None
            if any(mark in p.stdout for mark in ('⚠'.encode(),'❌'.encode(),b'# SKIP',b'# TODO')):
                return None
            with log.open(errors='replace') as lines:
                inputs = dependencies(lines)
            if inputs and test in inputs:
                return [test, inputs]
        except (OSError,subprocess.TimeoutExpired):
            return None


if __name__ == '__main__':
    i, n = map(int,sys.argv[1:])
    suites = sorted(str(p) for p in Path('tests').rglob('*.test.mjs')
                    if re.fullmatch(r'tests/[\w/-]+\.test\.mjs',str(p)) and 'plugin' not in str(p).lower())
    with ThreadPoolExecutor(3) as pool:
        results = [r for r in pool.map(observe,suites[i::n]) if r]
    if not results:
        raise SystemExit('No supported tests')
    for row in results:
        print('OBSERVED',os.getuid(),json.dumps(row,separators=(',',':')))
