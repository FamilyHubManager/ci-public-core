"""Derive the complement using only the immutable upstream release."""
import json
from pathlib import Path
import re
import sys

# Public tests that require inputs beyond the isolated replay.
RETRY = {'tests/' + name + '.test.mjs' for name in (
    'skill-standalone-install', 'upgrade-fixture-state',
    'find-installed-package', 'readme-usage-commands')}


def partition(root, staged, index, parts):
    if not 0 <= index < parts <= 16:
        raise ValueError('bad partition')
    sizes = {}
    for path in (root / 'tests').rglob('*.test.mjs'):
        name = path.relative_to(root).as_posix()
        if (not re.fullmatch(r'tests/[\w/-]+\.test\.mjs', name) or
                'plugin' in name.lower() or (name in staged and name not in RETRY)):
            continue
        if path.resolve() != path or not path.is_file():
            raise ValueError('unexpected public test path')
        sizes[name] = path.stat().st_size
    return sorted(sizes, key=lambda x: (-sizes[x], x))[index::parts]


if __name__ == '__main__':
    plan = Path(__file__).resolve().parents[1] / 'replay/plan.json'
    root = Path('upstream').resolve()
    tests = partition(root, json.loads(plan.read_text()), int(sys.argv[1]), int(sys.argv[2]))
    if not tests:
        raise SystemExit('empty partition')
    helper = root / 'tests/helpers.mjs'
    if helper.resolve() != helper:
        raise SystemExit('unexpected helper')
    with helper.open('ab') as stream:
        stream.write(b"\nprocess.on('exit',()=>{if(results().failed || results().warnings)process.exitCode=1;});\n")
    Path('suites.json').write_text(json.dumps(tests))
