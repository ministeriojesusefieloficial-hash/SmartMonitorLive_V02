import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/"servidor"))
from mixer import Slot

class DoisFaders(unittest.TestCase):
    def test_soma_mono_e_cena(self):
        s=Slot("A",route=4)
        s.update(volume=100,vol_a=50,vol_b=25)
        raw=np.tile(np.array([1000,2000],dtype="<i2"),96).tobytes()
        s.process(raw)  # rampa
        out=np.frombuffer(s.process(raw),dtype="<i2")
        self.assertTrue((out==1000).all())
        self.assertEqual(Slot(**s.data()).vol_b,25)

class SoMaster(unittest.TestCase):
    def test_sem_divisao(self):
        s=Slot("A",route=4,split=False); s.update(volume=100,vol_a=0)
        raw=np.tile(np.array([1000,3000],dtype="<i2"),96).tobytes()
        s.process(raw)
        self.assertTrue((np.frombuffer(s.process(raw),dtype="<i2")==2000).all())
