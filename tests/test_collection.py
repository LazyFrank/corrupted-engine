import unittest
import compare
import probe
import engine

class CollectionTests(unittest.TestCase):
    def test_real_collection(self):
        rows=probe.read_index()
        self.assertEqual(set(map(int,rows)),set(range(1,1421)))
        self.assertEqual(engine.inventory(rows)['distinct_image_uris'],1420)
        self.assertEqual(rows['333'],engine.parse_metadata(333,engine.load_json('examples/verified-333.json')))
        self.assertEqual(len(compare.comparisons(rows)),241)
        self.assertEqual(len(compare.comparisons(rows,True)),420)
        for trait,donor,control in [('Ears',1390,617),('Smoke',960,225)]:
            pair=next(iter(engine.match_pairs(rows,trait).values()))[0]
            self.assertEqual((pair['donor'],pair['control']),(donor,control))
