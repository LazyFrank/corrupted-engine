"""Exercise the collection-sized index without requesting any artwork."""
import io
import json
import tarfile
import unittest
from pathlib import Path

import collect
import engine


class DirectoryTests(unittest.TestCase):
    def test_full_synthetic_directory(self):
        example = Path(__file__).resolve().parents[1] / 'examples' / 'verified-333.json'
        data = json.loads(example.read_text())
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w') as archive:
            for n in range(1, 1421):
                data['name'] = f'Fixture #{n}'
                data['attributes'][2]['value'] = 'Test' if n % 2 else 'None'
                data['attributes'][3]['value'] = str((n - 1) // 2)
                raw = json.dumps(data).encode()
                member = tarfile.TarInfo('root/' + str(n))
                member.size = len(raw)
                archive.addfile(member, io.BytesIO(raw))
        rows = collect.collect(buf.getvalue())
        self.assertTrue(engine.inventory(rows)['complete'])
        self.assertEqual(len(engine.match_pairs(rows, 'Head')['Test']), 710)

    def test_reject_unexpected_archive(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w') as archive:
            archive.addfile(tarfile.TarInfo('art.gif'))
        with self.assertRaises(ValueError):
            collect.collect(buf.getvalue())
