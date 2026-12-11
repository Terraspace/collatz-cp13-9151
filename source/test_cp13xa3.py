"""Local smoke/regression tests; no changes to the research ledger."""
import json, tempfile, subprocess, unittest
from pathlib import Path
import numpy as np
import cp13xa3 as xa
import cp13xa3_verify as ev
class NativeTests(unittest.TestCase):
    def native(self, cwd, *args):
        p=subprocess.run([str(xa.EXE),*map(str,args)],cwd=cwd,capture_output=True,text=True,check=True)
        return json.loads(p.stdout)
    def test_cycle_and_stream(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=[Path(tmp)/x for x in ('dense','stream')];a.mkdir();b.mkdir()
            for level,tick,kind in [(8,7000,'lower'),(8,9500,'upper'),(12,8501,'lower'),(12,9000,'upper')]:
                co=xa.coeffs(tick,tick,True);L=3**(level-2)
                rng=np.random.default_rng(level);w=rng.uniform(.1,1,L).astype('<f8');w.tofile(a/'warm.bin');w.tofile(b/'warm.bin')
                for path,kernel in [(a,'cycle'),(b,'stream')]:self.native(path,'iterate',level,*co,3,0,1e-8,4,10,path/'warm.bin',kernel)
                np.testing.assert_allclose(np.fromfile(a/'checkpoint.bin',dtype='<f8'),np.fromfile(b/'checkpoint.bin',dtype='<f8'),rtol=1e-12,atol=1e-14)
                # Identical starting checkpoint: candidate files must match byte for byte.
                (b/'checkpoint.bin').write_bytes((a/'checkpoint.bin').read_bytes())
                co=xa.coeffs(tick,tick,kind=='upper')
                for path,kernel in [(a,'cycle'),(b,'stream')]:self.native(path,'candidate',level,*co,kind,10**9,4,kernel)
                self.assertEqual((a/'c.npy').read_bytes(),(b/'c.npy').read_bytes())
                if kind=='upper':self.assertEqual((a/'d.npy').read_bytes(),(b/'d.npy').read_bytes())
    def test_known_feasible_and_infeasible(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for tick,kind in [(8501,'lower'),(9000,'upper')]:
                co=xa.coeffs(tick,tick,True)
                self.native(p,'iterate',12,*co,240,0,1e-8,4,10,'-','stream')
                co=xa.coeffs(tick,tick,kind=='upper');self.native(p,'candidate',12,*co,kind,10**9,4,'stream')
                c=np.load(p/'c.npy');d=np.load(p/'d.npy') if kind=='upper' else None
                result=ev.check_arrays(12,tick,tick,kind,co,c,d)
                self.assertEqual(result['status'],'PASS')
                print('Exact new witness:',result)
    def test_memory(self):
        self.assertEqual(xa.estimate(20,'stream'),16*3**18+256*1024**2)
        self.assertLess(xa.estimate(20,'stream'),xa.estimate(20,'cycle'))
if __name__=='__main__':unittest.main()
