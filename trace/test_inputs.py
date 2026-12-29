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
