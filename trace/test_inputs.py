import unittest
from observe import safe, dependencies


class PublicInputs(unittest.TestCase):
    def test_only_selected_package_paths(self):
        for name in ['js-yaml', 'dotenv', 'undici', '@google/generative-ai']:
            self.assertTrue(safe('node_modules/' + name + '/package.json'))
        for path in ['node_modules/other/index.js', 'node_modules/js-yaml/../other',
                     'node_modules/js-yaml/plugin.js', '.git/config', '/etc/hosts',
                     'tests/../test.mjs', 'nested/node_modules/dotenv/main.js', 'node_modules/js-yaml/node_modules/other/index.js']:
            self.assertFalse(safe(path), path)

    def test_directory_and_plugin_reads_remain_ineligible(self):
        self.assertIsNone(dependencies(['getdents64(3</app/lib>, ... )']))
        self.assertIsNone(dependencies(['openat() = 3</app/plugins/test>']))

    def test_only_fixed_categories_for_excluded_paths(self):
        for path, category in [('plugins/one','plugin'), ('node_modules/other/index.js','package'), ('a b','other')]:
            counts = []
            self.assertIsNone(dependencies(['openat() = 3</app/' + path + '>'], counts.append))
            self.assertEqual(counts, ['restricted dependency ' + category])

    def test_absence_proves_the_first_missing_component_only(self):
        from observe import absence
        from unittest.mock import patch
        from pathlib import Path
        with patch.object(Path, 'lstat', side_effect=[object(), FileNotFoundError()]), patch.object(Path, 'is_symlink', return_value=False):
            self.assertEqual(absence('lib/node_modules/js-yaml/package.json'), '!lib/node_modules')
        for path in ['../bad', 'node_modules/js-yaml/node_modules/x', 'lib/plugin/a', '/app/path']:
            self.assertIsNone(absence(path))
        with patch.object(Path, 'lstat', return_value=object()), patch.object(Path, 'is_symlink', return_value=True):
            self.assertIsNone(absence('lib/a'))

    def test_candidate_markers_remain_separate_from_file_inputs(self):
        from unittest.mock import patch
        from pathlib import Path
        directory = 'getdents64(3</app/lib>, ... )'
        engine = 'openat() = 3</app/plugins/_engine.mjs>'
        with patch.object(Path, 'is_file', autospec=True, side_effect=lambda path: path.name.endswith('.mjs')):
            self.assertIsNone(dependencies([engine]))
            self.assertEqual(dependencies([directory,engine], candidates=True),
                             ['dir:lib','plugins/_engine.mjs'])
            for line in ['getdents64(3</app>, ... )','getdents64(3</app/plugins>, ... )',
                         'openat() = 3</app/plugins/_other.mjs>', 'openat() = 3</app/plugins.local/foo>']:
                self.assertIsNone(dependencies([line], candidates=True))
