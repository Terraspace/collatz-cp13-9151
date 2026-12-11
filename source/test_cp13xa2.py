import argparse, json, subprocess, tempfile, unittest, time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import cp13xa as v1
import cp13xa2 as v2
import cp13xa2_verify as ev

class NativeTests(unittest.TestCase):
    def call(self,path,*args):
        return json.loads(subprocess.run([str(v2.EXE),*map(str,args)],cwd=path,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout)
    def test_kernels(self):
        for k in (3,4,5,8,10):
            op=v1.Operator(k);co=v1.coeffs(8700,8700,True)
            rng=np.random.default_rng(k);initial=rng.uniform(.1,1,op.L);initial/=initial.max()
            reference=op.reduce(op.full(initial,*[w/v1.Q for w in co]))/initial
            for kernel in ('jacobi','cycle'):
                with tempfile.TemporaryDirectory() as td:
                    p=Path(td);initial.astype('<f8').tofile(p/'input.bin')
                    diag=self.call(p,'iterate',k,*co,1,0,1e-8,2,1,'input.bin',kernel)
                    self.assertAlmostEqual(diag['ratio_min'],reference.min(),places=12)
                    self.assertAlmostEqual(diag['ratio_max'],reference.max(),places=12)
                    np.testing.assert_allclose(np.fromfile(p/'checkpoint.bin',dtype='<f8'),initial,rtol=1e-14)
                    for kind in ('lower','upper'):
                        self.call(p,'candidate',k,*co,kind,10**9,2,kernel)
                        c=np.load(p/'c.npy',allow_pickle=False);ref,w,err=op.exact_candidate(initial,co,kind,10**9)
                        self.assertIsNone(err)
                        if kernel=='jacobi':np.testing.assert_array_equal(c,ref)
                        else:
                            self.assertTrue(np.all(c>=ref) if kind=='lower' else np.all(c<=ref))
                            w0=np.maximum(1,np.floor(initial*10**9)).astype('<i8');A,B,H=co
                            f=np.zeros(op.R,dtype='<i8');f[0::3]=B*w0[op.j2];f[2::3]=H*w0[op.j8]
                            rhs=A*c[op.perms[0]]+f
                            self.assertTrue(np.all(v1.Q*c<=rhs) if kind=='lower' else np.all(v1.Q*c>=rhs))
                        if kind=='upper':np.testing.assert_array_equal(np.load(p/'d.npy',allow_pickle=False),w)
    def test_exact_certificates(self):
        for kernel in ('cycle','jacobi'):
            for k,lo,hi,kind in ((12,8531,8531,'lower'),(12,8532,8532,'upper'),(13,8630,8630,'lower'),(14,8724,8724,'lower')):
                with tempfile.TemporaryDirectory() as td:
                    p=Path(td);co=v2.coeffs(lo,hi,True);diag=self.call(p,'iterate',k,*co,240,0,1e-8,4,20,'-',kernel)
                    co=v2.coeffs(lo,hi,kind=='upper');self.call(p,'candidate',k,*co,kind,10**9,4,kernel)
                    c=p/'c.npy';w=p/'d.npy' if kind=='upper' else None
                    result=v2.write_native_cert(p/'certificate',k,lo,hi,kind,co,c,w)
                    self.assertEqual(result['status'],'PASS');self.assertEqual(v1.ev.verify(p/'certificate'),result)
                    del c,w
    def test_retry_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            run=Path(td);v2.baseline(run)
            a=SimpleNamespace(min_level=12,max_level=12,max_tick=8531,max_attempts=1,retry_unknown=True,iterations=240,seconds=0,margin=1e-8,scale=10**9,ram_gib=0,disk_reserve_gib=0,threads=4,checkpoint_every=10,cold=False,kernel='cycle')
            r=v2.attempt(run,v2.Operator(12),8530,8530,a);self.assertEqual(r['status'],'certified_lower')
            p=run/'attempts'/'previous';p.mkdir(parents=True)
            v2.atomic_json(p/'result.json',{'version':v2.VERSION,'id':'previous','level':12,'lo_tick':8531,'hi_tick':8531,'status':'unknown'})
            result=v2.sweep(run,a);self.assertEqual(result['attempts'],3)
            self.assertTrue((run/'native_warm'/'level_12.bin').exists())
            self.assertEqual(v2.best_at(v2.load_records(run),12),8531)
            self.assertEqual(v2.sweep(run,a)['attempts'],3)
    def test_corrupt_witness(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);co=v2.coeffs(9900,10000,True);self.call(p,'iterate',5,*co,240,0,1e-8,2,10,'-','cycle');self.call(p,'candidate',5,*co,'upper',10**9,2,'cycle')
            c=np.load(p/'c.npy',allow_pickle=False);d=np.load(p/'d.npy',allow_pickle=False);v2.write_cert(p/'cert',5,9900,10000,'upper',co,c,d)
            with (p/'cert'/'c.npy').open('ab') as f:f.write(b'X')
            with self.assertRaises(ValueError):ev.verify(p/'cert')
    def test_memory(self):
        self.assertLess(v2.estimate(19),8*1024**3);self.assertLess(v2.estimate(19),v2.estimate(19,'jacobi'))
        self.assertGreater(v2.estimate(19),v2.estimate(18))
if __name__=='__main__':unittest.main()
