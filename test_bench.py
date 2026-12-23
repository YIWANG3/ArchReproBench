"""Offline checks. No test vote is written to the actual registry."""
import copy,csv,io,unittest,zipfile,tempfile,contextlib
from types import SimpleNamespace
from unittest.mock import patch
import score
from protocol import *
from pack import digest,encoded

class BenchTests(unittest.TestCase):
    def setUp(self):
        self.vote=score.read(ROOT/'demo/example.json')

    def test_inputs(self):
        seen=set()
        for i,r in CATALOG.items():
            self.assertEqual(len(r['photos']),3)
            self.assertEqual(len(r['checks']),3)
            self.assertEqual(len(set(r['views'])),3)
            self.assertIn('唯一复刻机位',task(r))
            for note in r['views']:
                self.assertTrue(note.strip() and note in task(r) and note in judge(r))
            self.assertTrue((ROOT/'previews'/(i+'.jpg')).is_file())
            pair=[]
            for t in TRACKS:
                with zipfile.ZipFile(ROOT/'packs'/f'{i}-{t}.zip') as z:
                    self.assertIsNone(z.testzip())
                    pair.append({f:z.read(f) for f in z.namelist()})
            self.assertEqual(pair[1].pop('starter.blend'),(ROOT/'inputs'/i/'starter.blend').read_bytes())
            self.assertEqual(pair[0],pair[1])
            self.assertEqual(set(pair[0]),{'CREDITS.md','TASK.md',*PHOTOS})
            self.assertEqual(pair[0]['TASK.md'],encoded(task(r)))
            self.assertEqual((ROOT/'judges'/(i+'.md')).read_text(),judge(r))
            for p in r['photos']:
                h=digest(pair[0][p['file']])
                self.assertEqual(h,p['sha256'])
                self.assertNotIn(h,seen)
                seen.add(h)
        self.assertEqual(len(seen),3*len(CATALOG))
        self.assertEqual(len(ALL_CASES),24)
        for i,r in ALL_CASES.items():
            self.assertEqual((ROOT/'tasks'/(i+'.md')).read_text(),task(r))
            self.assertEqual((ROOT/'judges'/(i+'.md')).read_text(),judge(r))
            self.assertTrue((ROOT/'inputs'/i/'starter.blend').is_file())
            for p in r['photos']:
                if p['bundled']:
                    self.assertEqual(score.sha(ROOT/'inputs'/i/p['file']),p['sha256'])

    def test_public_export(self):
        # Use all 48 manifest rows even when only public photos are installed.
        import pack
        with (ROOT/'release.csv').open(encoding='utf-8',newline='') as f:
            header,*rows=csv.reader(f)
        self.assertEqual(set(ALL_CASES)-set(PUBLIC),{'17','21'})
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            dst=Path(tmp)
            (dst/'packs').mkdir()
            for i in PUBLIC:
                for t in TRACKS:
                    name=f'{i}-{t}.zip'
                    (dst/'packs'/name).symlink_to(ROOT/'packs'/name)
            (dst/'packs'/'17-white.zip').write_bytes(b'private')
            with patch.object(pack,'ROOT',dst):
                pack.public_bundle(header,rows)
            with zipfile.ZipFile(dst/'packs'/'ArchReproBench-public22-v1.zip') as z:
                names={'README.md','manifest.csv','CREDITS.md'}
                names.update('judges/'+i+'.md' for i in PUBLIC)
                names.update(f'packs/{i}-{t}.zip' for i in PUBLIC for t in TRACKS)
                self.assertEqual(set(z.namelist()),names)
                report=list(csv.reader(io.StringIO(z.read('manifest.csv').decode())))
                self.assertEqual(report,[header]+[r for r in rows if r[0] in PUBLIC])
                self.assertEqual(len(report)-1,44)
                for i,_,_,name,h,_,jh in report[1:]:
                    self.assertEqual(digest(z.read('packs/'+name)),h)
                    self.assertEqual(digest(z.read('judges/'+i+'.md')),jh)
                self.assertEqual(z.read('CREDITS.md'),encoded("\n".join(credits(r) for r in PUBLIC.values())))

    def test_schema(self):
        self.assertEqual(score.evaluate(self.vote),28.75)
        for k in [-1,5,2.5,True,'3']:
            vote=copy.deepcopy(self.vote)
            vote['scores']['form']=k
            with self.assertRaises(ValueError):score.evaluate(vote)
        for s in ['', '没有两张侧移机位的充分证据','left shows geometry']:
            vote=copy.deepcopy(self.vote)
            vote['evidence']['depth']=s
            with self.assertRaises(ValueError):score.evaluate(vote)
        with self.assertRaises(ValueError):score.unique([('x',3),('x',4)])
        self.vote['scores']={k:4 for k in RUBRIC}
        self.assertEqual(score.evaluate(self.vote),100)

    def test_summary(self):
        plan=score.registry()
        self.assertEqual(len(plan),TRIAL_COUNT)
        for row in plan.values():score.verify_pack(row)
        values={k:100 if r['track']=='white' else 40 for k,r in plan.items()}
        results=score.aggregate(plan,values)
        self.assertTrue(all(r['delta']==60 and r['paired_n']==len(CATALOG) for r in results))
        bid=next(k for k,r in plan.items() if r['agent']==AGENTS[0] and r['track']=='white')
        del values[bid]
        row=score.aggregate(plan,values)[0]
        self.assertIsNone(row['white'])
        self.assertIsNone(row['delta'])
        self.assertEqual(row['paired_n'],len(CATALOG)-1)
        values[bid]=0
        self.assertEqual(score.aggregate(plan,values)[0]['white'],round(100*(len(CATALOG)-1)/len(CATALOG),3))
        with self.assertRaises(ValueError):score.aggregate(plan,{'fake':12})

    def test_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            d=Path(tmp)
            for sub in ['judges','packs']:(d/sub).symlink_to(ROOT/sub,target_is_directory=True)
            with patch.object(score,'PRIVATE',d/'private'),patch.object(score,'ROOT',d):
                plan=score.registry()
                with self.assertRaises(ValueError):score.config()
                conf=d/'private/settings.json'
                conf.write_text(json.dumps(dict(version=VERSION,suite=SUITE,agents={a:"test" for a in AGENTS},judge="fixture",judge_settings="test",machine_and_tools="test",budget_sec=1800)))
                ids=[k for k,r in plan.items() if r['case']=='03']
                (d/'blind').mkdir()
                (d/'blind'/ids[0]).symlink_to(ROOT/'demo/probe-03',target_is_directory=True)
                a=SimpleNamespace(command='record',blind_id=ids[0],vote=ROOT/'demo/example.json',scene=ROOT/'demo/probe.blend',elapsed=20,usage='test',resolution=None)
                score.record(a,plan)
                with self.assertRaises(ValueError):score.record(a,plan)
                rec=score.read(d/'private/records'/(ids[0]+'.json'))
                rec['vote']['review']=['occlusion']
                with self.assertRaises(ValueError):score.validate(rec,plan[ids[0]],score.config())
                a.command='invalid'
                a.blind_id=ids[1]
                a.reason='test fixture'
                score.record(a,plan)
                scores=score.report(plan)
                self.assertEqual(sum(v['white_n']+v['scratch_n'] for v in scores),2)
                self.assertEqual(sum(v['white_failed']+v['scratch_failed'] for v in scores),1)
                self.assertTrue(all(v['delta'] is None for v in scores))

if __name__=='__main__':unittest.main(verbosity=2)
