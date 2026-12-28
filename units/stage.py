"""Stage only the reviewed built-in Node units from the public Git snapshot."""
import hashlib
import json
from pathlib import Path
import re
import sys


def stage(upstream, target, manifest):
    if len(manifest) != 42:
        raise ValueError('Unexpected unit count')
    for test, inputs in manifest.items():
        if test not in inputs or not re.fullmatch(r'tests/[\w-]+\.test\.mjs', test):
            raise ValueError('Invalid unit')
        for name, digest in inputs.items():
            if 'plugin' in name.lower() or name != 'tracker-aliases.json' and not re.fullmatch(r'(?:[\w-]+/)*[\w-]+(?:\.test)?\.(?:mjs|md|tex)', name):
                raise ValueError('Invalid source')
            src = upstream / name
            if src.resolve() != upstream.resolve() / name or not src.is_file():
                raise ValueError('Expected regular input')
            data = src.read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('Source mismatch')
            out = target / name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)


if __name__ == '__main__':
    stage(Path(sys.argv[1]), Path(sys.argv[2]),
          json.loads(Path(__file__).with_name('manifest.json').read_text()))
