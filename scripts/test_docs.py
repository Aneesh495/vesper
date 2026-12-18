import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


class DiagramExports(unittest.TestCase):
    def test_stale_identity_fails_even_when_group_count_matches(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'scripts').mkdir()
            (root / 'README.md').write_text('# fixture\n', encoding='utf-8')
            diagrams = root / 'docs' / 'diagrams'
            diagrams.mkdir(parents=True)
            script = root / 'scripts' / 'docs.py'
            shutil.copy(ROOT / 'scripts' / 'docs.py', script)
            original = 'digraph { build -> start; build -> inspect; }\n'
            for i in range(12):
                source = diagrams / f'architecture{i}.dot'
                source.write_text(original, encoding='utf-8')
                rendered = subprocess.check_output(['dot', '-Tsvg', source])
                source.with_suffix('.svg').write_bytes(rendered)

            def check():
                return subprocess.run(
                    [sys.executable, script], cwd=root, capture_output=True, text=True,
                    env={**os.environ, 'PYTHONUTF8': '1'}, check=False,
                )

            clean = check()
            self.assertEqual(clean.returncode, 0, clean.stderr)
            (diagrams / 'architecture0.dot').write_text(
                'digraph { build -> start; start -> inspect; }\n', encoding='utf-8',
            )
            stale = check()
            self.assertEqual(stale.returncode, 1, stale.stdout + stale.stderr)
            self.assertIn('architecture0.dot: diagram SVG does not match graph structure', stale.stderr)


if __name__ == '__main__':
    unittest.main()
