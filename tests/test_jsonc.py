import unittest

from config_setup.jsonc import update_jsonc


class JsoncTests(unittest.TestCase):
    def test_malformed_content_cannot_be_silently_repaired(self):
        for data in (b'{,}', b'{"x":[,]}', b'{"x":NaN}', b'{"x":1,"x":2}'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                update_jsonc(data, {"theme": "demo"})

    def test_nested_updates_keep_unrelated_bytes(self):
        data = b'{"a": {"test": 1, /* x */ "other": ",}",}, // end\n}'
        edited = update_jsonc(data, {"a": {"test": True}})
        self.assertEqual(edited, data.replace(b"1", b"true"))
