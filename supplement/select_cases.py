"""Only use checked-in test names from the pinned public tree."""
from pathlib import Path
import json
import re
import sys


def cases(root, names, index):
    if not 0 <= index < 2 or len(names) != len(set(names)):
        raise ValueError('invalid partition')
    for name in names:
        path = root / name
        if (not re.fullmatch(r'tests/[\w/-]+\.test\.mjs', name) or
                'plugin' in name.lower() or path.resolve() != path or not path.is_file()):
            raise ValueError('unexpected public test')
    return sorted(names, key=lambda x: (-(root / x).stat().st_size, x))[index::2]


if __name__ == '__main__':
    root = Path('upstream').resolve()
    names = json.loads(Path(__file__).with_name('suites.json').read_text())
    selected = cases(root, names, int(sys.argv[1]))
    helper = root / 'tests/helpers.mjs'
    if helper.resolve() != helper or not selected:
        raise SystemExit('invalid source')
    with helper.open('ab') as stream:
        stream.write(b"\nprocess.on('exit',()=>{if(results().failed || results().warnings)process.exitCode=1;});\n")
    Path('suites.json').write_text(json.dumps(selected))
