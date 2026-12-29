"""Materialize only observed public files, in a separate tree per test."""
import hashlib
import json
from pathlib import Path
import re
import sys


def stage(root, plan, index, count, out):
    if not 0 <= index < count <= 16:
        raise ValueError('Bad partition')
    for test in sorted(plan)[index::count]:
        if not re.fullmatch(r'tests/[\w/-]+\.test\.mjs', test) or test not in plan[test]:
            raise ValueError('Bad test')
        folder = out / hashlib.sha256(test.encode()).hexdigest()
        for name in plan[test]:
            if (not re.fullmatch(r'[\w./-]+', name) or 'plugin' in name.lower()
                    or any(p in ('', '.', '..', '.git') for p in name.split('/'))):
                raise ValueError('Bad source')
            if 'node_modules' in name.split('/'):
                if (name.split('/').count('node_modules') != 1 or
                        not name.startswith(('node_modules/js-yaml/', 'node_modules/dotenv/', 'node_modules/undici/'))):
                    raise ValueError('Unapproved package')
            src = root / name
            if src.resolve() != src or not src.is_file():
                raise ValueError('Missing source')
            contents = src.read_bytes()
            if name == 'tests/helpers.mjs':
                # Surface counter failures to node --test at the end of each run.
                contents += b"\nprocess.on('exit',()=>{if(results().failed || results().warnings)process.exitCode=1;});\n"
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(contents)
        (folder / 'entry').write_text(test)


if __name__ == '__main__':
    stage(Path('upstream').resolve(), json.loads(Path(__file__).with_name('plan.json').read_text()),
          int(sys.argv[1]), int(sys.argv[2]), Path('cases'))
