"""Language tests: catalogue, invariants, validation and static viewer localization."""
import ast
import json
import re
import tempfile
import unittest
from pathlib import Path

from SpeleoMapGenerator import smg_i18n as i18n
from SpeleoMapGenerator import smg_export_3d as viewer
from SpeleoMapGenerator.smg_las_header import read_las_header
from SpeleoMapGenerator.smg_terrain_security import require_online


class LocalizationTest(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("it")

    def test_default_and_reversible_language(self):
        i18n.set_language("it")
        self.assertEqual(i18n.tr("Rilievo"), "Rilievo")
        i18n.set_language("en")
        self.assertEqual(i18n.tr("Rilievo"), "Survey")
        self.assertEqual(i18n.tr("unknown input"), "unknown input")
        with self.assertRaises(ValueError):
            i18n.set_language("fr")
        self.assertEqual(i18n.language(), "en")

    def test_printf_signatures(self):
        pattern = re.compile(r'%(?:\([^)]+\))?[#0 +\-]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[hlL]?[diouxXeEfFgGcrsa%]')
        for it, en in i18n.ENGLISH.items():
            self.assertEqual(pattern.findall(it), pattern.findall(en), it)

    def test_all_static_tr_calls_have_catalog_entries(self):
        root = Path(i18n.__file__).parent
        for p in root.glob("*.py"):
            for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr" and node.args:
                    src = node.args[0]
                    if isinstance(src, ast.Constant):
                        self.assertIn(src.value, i18n.ENGLISH, (p.name, node.lineno))

    def test_security_and_las_diagnostics(self):
        i18n.set_language("en")
        with self.assertRaisesRegex(PermissionError, "Online services not authorized"):
            require_online(False)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.las"
            p.write_bytes(b"bad")
            with self.assertRaisesRegex(RuntimeError, "LAS"):
                read_las_header(str(p))

    def test_viewer_data_and_script_escaping_unchanged(self):
        title = 'Vista libera <script>__META__</script>'
        meta = {"name": title, "n": 17, "axis": [[0, 0, 0]]}
        i18n.set_language("it")
        it = viewer._render_viewer_html(title, ["/* bundled code */"], meta, "YWJj", "ZGVm")
        i18n.set_language("en")
        en = viewer._render_viewer_html(title, ["/* bundled code */"], meta, "YWJj", "ZGVm")
        self.assertIn('<html lang="en">', en)
        self.assertIn("Walk the axis", en)
        self.assertIn("Vista libera &lt;script&gt;__META__&lt;/script&gt;", en)
        self.assertIn("/* bundled code */", en)
        for label in ("META", "POS_B64", "COL_B64"):
            regex = r"const " + label + r" = (.*?);"
            self.assertEqual(re.search(regex, it).group(1), re.search(regex, en).group(1))
        self.assertEqual(json.loads(re.search(r"const META = (.*?);", en).group(1)), meta)

    def test_all_english_viewer_static_replacements_apply(self):
        i18n.set_language("en")
        template = viewer._viewer_template()
        for original, translated in viewer._VIEWER_ENGLISH:
            self.assertIn(translated, template)
        self.assertIn("Vista libera", viewer._HTML)
