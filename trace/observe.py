"""Observe a pinned public snapshot only. Never publish test output or trace contents."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile


def ordinary(path):
    if not re.fullmatch(r'[\w./@+-]+', path) or 'plugin' in path.lower():
        return False
    if any(v in ('', '.', '..', '.git') for v in path.split('/')):
        return False
    return True


def safe(path):
    if not ordinary(path):
        return False
    if 'node_modules' in path.split('/'):
        return path.split('/').count('node_modules') == 1 and path.startswith(('node_modules/js-yaml/', 'node_modules/dotenv/',
                                'node_modules/undici/', 'node_modules/@google/generative-ai/'))
    return True


def absence(path):
    # Node walks up from the importing file. An absent package directory
    # excludes every descendant. Never turn this into a positive file read.
    if not ordinary(path):
        return None
    parts = path.split('/')
    if 'node_modules' in parts and parts.count('node_modules') != 1:
        return None
    for i in range(len(parts)):
        candidate = '/'.join(parts[:i + 1])
        try:
            Path(candidate).lstat()
        except FileNotFoundError:
            if safe(candidate) or parts[i] == 'node_modules':
                return '!' + candidate
            return None
        if Path(candidate).is_symlink():
            return None
    return None


def category(path):
    if 'plugin' in path.lower():
        return 'plugin'
    if 'node_modules' in path.split('/'):
        return 'package'
    return 'other'


# These files belong to the pinned upstream framework. Never follow
# extension directories or allow a wildcard for framework paths.
FRAMEWORK = frozenset('plugins/_' + name + '.mjs' for name in ('engine', 'net', 'lock', 'registry'))


def dependencies(lines, reject=lambda reason: None, *, candidates=False):
    found = set()
    for line in lines:
        if '/app' not in line:
            continue
        if 'getdents64(' in line and '</app' in line:
            directory = re.search(r'getdents64\(\d+</app/([^>]+)>', line)
            if not candidates or not directory or not safe(directory[1]):
                return reject('directory read')
            found.add('dir:' + directory[1])
        # strace -yy resolves successful file descriptors even after chdir.
        for path in re.findall(r'</app/([^>]+)>', line):
            if not safe(path) and not (candidates and path in FRAMEWORK):
                return reject('restricted dependency ' + category(path))
            if Path(path).is_file():
                found.add(path)
        if 'ENOENT' in line:
            for path in re.findall(r'"/app/([^"]+)"', line):
                missing = absence(path)
                if not missing:
                    return reject('restricted absence ' + category(path))
                found.add(missing)
    return sorted(found)


def observe(test):
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp, 'calls')
        # Use the release's documented child sandbox. A separate native replay
        # below owns a fresh data root and checks drift without tracing.
        sandbox = Path(tmp, 'career-ops-test-data-observer')
        sandbox.mkdir()
        try:
            p = subprocess.run(['timeout','35','strace','--seccomp-bpf','-qq','-f','-yy','-s','512',
                '-e','trace=%file,getdents64','-o',str(log),'node','--test',
                '--test-reporter=tap','--experimental-test-isolation=none',test],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45,
                env={**os.environ,'TMPDIR':tmp,'CAREER_OPS_TEST_DATA_ROOT':str(sandbox)})
            if p.returncode:
                return 'timeout' if p.returncode == 124 else 'execution'
            if log.stat().st_size > 32*1024*1024:
                return 'size'
            if not re.search(rb'^# pass [1-9]\d*$',p.stdout,re.M) or any(
                p.stdout.count(b'# '+key+b' 0\n') != 1 for key in (b'skipped',b'todo',b'fail',b'cancelled')):
                return 'TAP'
            if any(mark in p.stdout for mark in ('⚠'.encode(),'❌'.encode(),b'# SKIP',b'# TODO')):
                return 'reported issue'
            with log.open(errors='replace') as lines:
                reasons = []
                inputs = dependencies(lines, reasons.append, candidates=True)
            if reasons:
                return reasons[0]
            if inputs and test in inputs:
                if 'tests/helpers.mjs' in inputs:
                    replay = subprocess.run(['timeout','35','node','--test','--test-reporter=tap',test],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45,
                        env={**os.environ,'TMPDIR':tmp})
                    if replay.returncode or any(mark in replay.stdout for mark in
                        ('⚠'.encode(),'❌'.encode(),b'# SKIP',b'# TODO')):
                        return 'replay execution'
                    if not re.search(rb'^# pass [1-9]\d*$',replay.stdout,re.M):
                        return 'replay TAP'
                return [test, inputs]
        except (OSError,subprocess.TimeoutExpired):
            return 'timeout or IO'


if __name__ == '__main__':
    i, n = map(int,sys.argv[1:])
    suites = sorted(str(p) for p in Path('tests').rglob('*.test.mjs')
                    if re.fullmatch(r'tests/[\w/-]+\.test\.mjs',str(p)) and 'plugin' not in str(p).lower())
    # Spread large suites across workers and start them first.
    suites.sort(key=lambda name: -Path(name).stat().st_size)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(observe, suites[i::n]))
    results = [row for row in rows if isinstance(row, list)]
    counts = Counter(row or 'missing source' for row in rows if not isinstance(row, list))
    print('EXCLUDED', os.getuid(), json.dumps(counts, sort_keys=True))
    for test, row in zip(suites[i::n], rows):
        if not isinstance(row, list):
            print('REASON', os.getuid(), hashlib.sha256(test.encode()).hexdigest(), row or 'missing source')
    if not results:
        raise SystemExit('No supported tests')
    for row in results:
        kind = 'CANDIDATE' if any(x in FRAMEWORK or x.startswith('dir:') for x in row[1]) else 'OBSERVED'
        print(kind, os.getuid(), json.dumps(row,separators=(',',':')))
