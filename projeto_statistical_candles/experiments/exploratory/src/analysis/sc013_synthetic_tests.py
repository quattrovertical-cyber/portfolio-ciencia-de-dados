"""SC-013.G0 synthetic-only acceptance candidate; never loads CP-030 data."""
import hashlib
import json
import platform
import sys
import traceback
import unittest
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
import sc013_permutation as perm
import sc013_metrics as metrics
import sc013_compare as cmp
import sc013_integration as integ
from sc013_persistence import Sandbox, write_json, read_json

ROOT = Path(__file__).resolve().parents[2]


def reference_fixture(lot):
    """Analytical table fixture for comparator and persistence only.
    It is not a physically realized permutation. Integration uses a separate
    constant +1 long segment and a direct boundary index oracle.
    """
    cov, met = [], []
    for rep in range(lot.first, lot.last+1):
        for scale in (*cmp.SCALES, "ALL_SCALES"):
            all_scale = scale == "ALL_SCALES"
            cov.append(dict(block_size=lot.block_size, replicate=rep, scale=scale,
                window_count=2, boundary_count=0, clean_windows=2,
                contaminated_windows=0, clean_fraction=1., contaminated_fraction=0.,
                zero_boundary_windows=2, one_boundary_windows=np.nan if all_scale else 0,
                two_or_more_boundary_windows=np.nan if all_scale else 0,
                mean_boundaries_per_window=np.nan if all_scale else 0.,
                max_boundaries_per_window=np.nan if all_scale else 0))
            if all_scale:
                continue
            for group in ("clean", "contaminated"):
                n = 2 if group == "clean" else 0
                for name, val in zip(cmp.METRICS, (1.,0.,0.,1.,1.,0.,1.,0.)):
                    met.append(dict(block_size=lot.block_size, replicate=rep, scale=scale,
                        group=group, metric=name, window_count=n, original_valid_count=n,
                        synthetic_valid_count=n, paired_valid_count=n,
                        original_mean=val if n else np.nan,
                        synthetic_mean=val if n else np.nan,
                        mean_difference=0. if n else np.nan,
                        original_median=val if n else np.nan,
                        synthetic_median=val if n else np.nan,
                        median_difference=0. if n else np.nan))
    return pd.DataFrame(cov), pd.DataFrame(met)


class Cases(unittest.TestCase):
    def test_segments_and_no_rng_single_block(self):
        valid = np.array([True, True, False, True, False])
        seg = perm.segments_from_mask(valid)
        self.assertEqual(seg, ((0,2),(3,4)))
        rng = perm.initial_rng()
        before = perm.state_snapshot(rng)
        plan = perm.make_plan(seg, 5, rng)
        self.assertEqual(plan.orders, ((0,), (0,)))
        self.assertEqual(before, perm.state_snapshot(rng))

    def test_short_block_consecutive_and_nonconsecutive(self):
        x = np.array([1.,2.,3.,4.,5.,6.,7.])
        valid = np.ones(7, dtype=bool)
        seg = ((0,7),)
        for order, expected, boundaries in (
            ((0,1,2), [1,2,3,4,5,6,7], []),
            ((2,0,1), [7,1,2,3,4,5,6], [1]),
            ((1,0,2), [4,5,6,1,2,3,7], [3,6])):
            y, b, meta = perm.reconstruct(x,valid,perm.Plan(3,seg,(order,)))
            np.testing.assert_array_equal(y,expected)
            self.assertEqual(np.flatnonzero(b).tolist(),boundaries)
            self.assertEqual(meta,dict(segment_count=1,block_count=3,
                artificial_joins=len(boundaries),short_final_blocks=1))
        with self.assertRaises(ValueError):
            perm.reconstruct(x,valid,perm.Plan(3,seg,((0,0,2),)))

    def test_bitwise_and_invalid_gap(self):
        x=np.array([-0.,0.,3.,99.,-2.,1.])
        valid=np.array([1,1,1,0,1,1],dtype=bool)
        y,b,_=perm.reconstruct(x,valid,perm.Plan(2,((0,3),(4,6)),((1,0),(0,))))
        np.testing.assert_array_equal(y[:3].view(np.uint64),x[[2,0,1]].view(np.uint64))
        self.assertEqual(y[3],0.)
        self.assertFalse(b[3])
        with self.assertRaises(ValueError):
            metrics.evaluate_windows(x,np.array([1]),4,valid)

    def test_boundary_endpoints(self):
        b=np.array([1,0,0,1,0,1,0],dtype=bool)
        np.testing.assert_array_equal(perm.boundary_counts(b,np.array([0,1,2,3]),4),
                                      [1,1,2,1])
        np.testing.assert_array_equal(perm.boundary_counts(b,np.array([0,3]),1),[0,0])

    def test_manual_metrics(self):
        x=np.array([[2.,0.,-1.,-1.],[0.,0.,0.,0.],[0.,3.,0.,0.],[1.,0.,1.,-2.]])
        expected=np.array([[.25,.5,.25,1.,0.,.5,.25,.5],
                           [0.,0.,1.,0.,0.,np.nan,0.,0.],
                           [.25,0.,.75,.75,1.,np.nan,.25,0.],
                           [.5,.25,.25,1.,0.,.5,.25,.25]])
        np.testing.assert_allclose(metrics.window_metrics(x),expected,rtol=0,atol=1e-12,equal_nan=True)

    def test_paired_and_empty(self):
        a=np.zeros((3,8)); b=np.zeros((3,8))
        a[:,5]=[0.,1.,np.nan]; b[:,5]=[np.nan,.25,1.]
        a[:,3]=[0.,1.,100.]; b[:,3]=[10.,20.,100.]
        rows=metrics.summarize_pair(a,b,np.ones(3,dtype=bool))
        alt=rows[5]
        self.assertEqual((alt["original_valid_count"],alt["synthetic_valid_count"],
                          alt["paired_valid_count"]),(2,2,1))
        self.assertEqual(alt["median_difference"],-.75)
        self.assertEqual(rows[3]["median_difference"],10.)
        self.assertNotEqual(rows[3]["median_difference"],
                            rows[3]["synthetic_median"]-rows[3]["original_median"])
        for row in metrics.summarize_pair(a,b,np.zeros(3,dtype=bool)):
            self.assertEqual(row["paired_valid_count"],0)
            self.assertTrue(np.isnan(row["mean_difference"]))

    def test_manifest_and_state_replay(self):
        self.assertEqual(len(integ.MANIFEST),100)
        actual = [(l.block_size, rep) for l in integ.MANIFEST for rep in range(l.first,l.last+1)]
        expected = [(block,rep) for block in (5,15,30,60,120) for rep in range(1,201)]
        self.assertEqual(actual,expected)
        self.assertEqual(len({l.id for l in integ.MANIFEST}),100)
        self.assertTrue(all(l.last-l.first+1==10 for l in integ.MANIFEST))
        self.assertEqual([(l.id,l.block_size,l.first,l.last) for l in
                          (integ.MANIFEST[0],integ.MANIFEST[19],integ.MANIFEST[20],integ.MANIFEST[-1])],
                         [("L01",5,1,10),("L20",5,191,200),
                          ("L21",15,1,10),("L100",120,191,200)])
        pre=perm.state_snapshot(perm.initial_rng()); seg=((0,21),(22,25))
        p,m=integ.plan_lot(integ.MANIFEST[0],seg,pre)
        q,n=integ.plan_lot(integ.MANIFEST[0],seg,pre)
        self.assertEqual(p,q); self.assertEqual(m,n)
        oracle=np.random.default_rng(20261215)
        for _,plan in p:
            self.assertEqual(plan.orders,(tuple(oracle.permutation(5)),(0,)))
        self.assertEqual(m["post_state"],oracle.bit_generator.state)

    def test_comparator_positive_negative(self):
        lot=integ.MANIFEST[0]; cov,met=reference_fixture(lot)
        def check(c,r,kind):
            return cmp.compare_tables(c,r,kind=kind,block_size=5,first=1,last=10,
                                      lot="L01",version="synthetic")
        ref=met.drop(columns=["paired_valid_count"])
        self.assertEqual(check(met.iloc[::-1],ref,"metrics")["status"],"PASS")
        self.assertEqual(check(cov.iloc[::-1],cov,"coverage")["status"],"PASS")
        for delta, status in ((5e-10,"PASS"),(2e-9,"FAIL")):
            c=cov.copy(); c.loc[0,"clean_fraction"]+=delta
            self.assertEqual(check(c,cov,"coverage")["status"],status)
        for field,value in (("clean_windows",2.0000000001),("clean_fraction",np.inf),
                            ("clean_fraction",np.nan),("replicate",999)):
            c=cov.copy()
            if field == "clean_windows":
                c[field]=c[field].astype("float64")
            c.loc[0,field]=value
            self.assertEqual(check(c,cov,"coverage")["status"],"FAIL")
        self.assertEqual(check(cov.iloc[1:],cov,"coverage")["status"],"FAIL")
        self.assertEqual(check(pd.concat([cov,cov.iloc[:1]]),cov,"coverage")["status"],"FAIL")
        c=met.copy(); c.loc[0,"paired_valid_count"]=3
        self.assertEqual(check(c,ref,"metrics")["status"],"FAIL")

    def test_integration_direct_boundary_oracle(self):
        x=np.ones(125,dtype=np.float64); valid=np.ones(125,dtype=bool)
        starts=np.array([0,1,6],dtype=np.int64)
        prepared=integ.prepare(x,valid,{w:starts for w in perm.BLOCK_SIZES},expected_common=3)
        # Blocks 1,0,2,...,24: joins at destination 5 and 10 only.
        plan=perm.Plan(5,((0,125),),((1,0,*range(2,25)),))
        row=integ.evaluate_replica(prepared,plan,1)
        self.assertEqual(row["metadata"]["artificial_joins"],2)
        for w,cov in zip(perm.BLOCK_SIZES,row["coverage"]):
            expected=[sum(int(s)<b<=int(s)+w-2 for b in (5,10)) for s in starts]
            self.assertEqual(cov["clean_windows"],expected.count(0))
            self.assertEqual(cov["max_boundaries_per_window"],max(expected))
            self.assertAlmostEqual(cov["mean_boundaries_per_window"],sum(expected)/3)
        self.assertEqual(row["coverage"][-1]["clean_windows"],row["coverage"][-2]["clean_windows"])
        for m in row["metrics"]:
            if m["window_count"]:
                self.assertEqual(m["mean_difference"],0.)
            else:
                self.assertTrue(np.isnan(m["mean_difference"]))
        with self.assertRaises(ValueError):
            integ.prepare(x,valid,{w:starts if w!=120 else starts+1 for w in perm.BLOCK_SIZES},
                          expected_common=3)

    def test_sandbox_resume_and_corruption(self):
        # Persistence-only fixture; callbacks are deliberately artificial.
        box=Sandbox(self.output,"resume",{"mode":"synthetic","fixture":"persistence-only"})
        seg=((0,21),)
        def evaluate(plan,rep):
            return {"replicate":rep,"plan":plan.digest()}
        def compare(lot,results,manifest):
            cov,met=reference_fixture(lot)
            return dict(status="PASS",lot=lot.id,coverage=cov,metrics=met,
                        reports=[{"status":"PASS","discrepancies":[]}],replica_evidence=results)
        def interrupted(plan,rep):
            raise RuntimeError("simulated interruption")
        with box.writer():
            before=box.chain(seg)
            with self.assertRaises(RuntimeError):
                box.run_next(seg,interrupted,compare)
            self.assertEqual(box.chain(seg),before)
            failure=next((box.root/"L01").glob("*/exception.json"))
            self.assertEqual(read_json(failure)["status"],"FAIL")
            self.assertEqual(box.run_next(seg,evaluate,compare)["lot"],"L01")
            self.assertEqual(box.chain(seg)[0],1)
            with self.assertRaises(FileExistsError):
                with Sandbox(self.output,"resume",box.provenance).writer():
                    pass
        with box.writer():
            self.assertEqual(box.run_next(seg,evaluate,compare)["lot"],"L02")
            self.assertEqual(box.chain(seg)[0],2)
            marker=read_json(box.root/"L01"/"confirmed.json")
            path=box.root/"L01"/marker["attempt"]/"coverage.csv"
            # Deliberate corruption isolated to synthetic test namespace.
            path.write_bytes(path.read_bytes()+b"CORRUPTION")
            with self.assertRaises(ValueError):
                box.chain(seg)


def main():
    expected_prefix=(ROOT.parents[1]/".venv").resolve()
    if Path(sys.prefix).resolve() != expected_prefix:
        raise SystemExit(f"Wrong environment: {sys.prefix}; expected {expected_prefix}")
    started=datetime.now(timezone.utc)
    output=ROOT/"data/analysis/independent_reproduction/st"/(
        started.strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    output.mkdir(parents=True)
    Cases.output=output
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Cases)
    records=[]
    for test in suite:
        result=unittest.TestResult()
        test.run(result)
        records.append({"case":test.id(),"status":"PASS" if result.wasSuccessful() else "FAIL",
                        "failures":[msg for _,msg in result.failures+result.errors]})
    modules=("sc013_synthetic_tests.py","sc013_permutation.py","sc013_metrics.py",
             "sc013_compare.py","sc013_integration.py","sc013_persistence.py")
    report={"schema_version":1,"scope":"G0 synthetic only","replicas_executed_production":0,
            "started_utc":started.isoformat(),"finished_utc":datetime.now(timezone.utc).isoformat(),
            "environment":{"python":sys.version,"executable":sys.executable,"prefix":sys.prefix,"platform":platform.platform(),
                           "numpy":np.__version__,"pandas":pd.__version__,"pyarrow":version("pyarrow")},
            "lock_sha256":hashlib.sha256((ROOT.parents[1]/"uv.lock").read_bytes()).hexdigest(),
            "code_sha256":{name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                           for name in modules},
            "cases":records,"status":"PASS" if all(x["status"]=="PASS" for x in records) else "FAIL"}
    path=output/"report.json"
    write_json(path,report)
    print(json.dumps(report,indent=2))
    print("Report:",path)
    print("Report SHA256:",hashlib.sha256(path.read_bytes()).hexdigest())
    return 0 if report["status"]=="PASS" else 1


if __name__=="__main__":
    raise SystemExit(main())
