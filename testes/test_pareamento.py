import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"servidor"))
from mixer import new_slots, apply_pairing

class Pareamento(unittest.TestCase):
    def test_persiste_e_desparea(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"p.json"
            a=apply_pairing(new_slots(),p); b=apply_pairing(new_slots(),p)
            self.assertEqual((a[0].token,a[0].pin),(b[0].token,b[0].pin))
            c=apply_pairing(new_slots(),p,reset=0)
            self.assertNotEqual(c[0].token,a[0].token); self.assertEqual(c[1].token,a[1].token)
