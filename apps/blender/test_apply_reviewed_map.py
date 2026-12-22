"""Exercise map promotion on disposable files only. Run with python3 -B."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

import apply_reviewed_map as tool
import review_status as review
import stage_reviewed as stage


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value,str) else json.dumps(value))


class MapPromotion(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.root = root = self.home/'apps/blender'
        self.assets = assets = self.home/'packages/assets'
        gis = self.home/'packages/gis'
        self.out = out = self.home/'stage'
        self.master = root/'Gwacheon-Real.blend'
        self.candidate = root/'.Approved-fixture-r2.blend'
        queue = root/'review-queue'
        batch = '20261216-fixture'
        self.enterContext(patch.multiple(stage,ROOT=root,MASTER=self.master,ASSETS=assets,GIS=gis,
                                         MAP_TESTS={batch:'test_fixture.py'}))
        spec = dict(sources=[['sample','study',['B_1']]],bankGrowth=False)
        self.enterContext(patch.multiple(review,ROOT=root,QUEUE=queue,GIS=gis,batches=lambda:{batch:spec}))
        self.draft = d = queue/batch/'r2'
        self.base = b = queue/batch/'baseline'
        self.targets = [self.master, *(assets/n for n in tool.FILES)]
        for path in self.targets:
            write(path,'old '+path.name)
            write(b/path.name,path.read_text())
        write(b/'sha256.json',{p.name:stage.sha(p) for p in self.targets})
        self.archive = queue/'baselines'/stage.sha(self.master)/self.master.name
        write(self.archive,self.master.read_text())
        district = d/'district.blend'
        write(district,'district')
        write(d/'B_1.blend','individual')
        render = d/'renders/B_1/front.png'
        write(render,'view')
        entry = dict(id='B_1',file='B_1.blend',sha256=stage.sha(d/'B_1.blend'),status='pending')
        write(d/'queue.json',dict(batch=batch,recipe=spec,inputs={},districtSHA256=stage.sha(district),
                                  entries=[entry]))
        write(d/'decisions/B_1.json',dict(id='B_1',result='approved',note='checked',
              sha256=entry['sha256'],districtSHA256=stage.sha(district),manifestSHA256=stage.sha(d/'queue.json'),
              renders={'renders/B_1/front.png':stage.sha(render)}))
        for name in ('review_buildings.py','review_status.py','draft_queue.py','stage_reviewed.py','export.py'):
            write(root/name,name)
        for name in ('walk.py','navigation.py','test_fixture.py'):
            write(gis/name,name)
        for name in stage.GENERATED:
            write(gis/'generated'/name,name)
            write(out/'before/generated'/name,name)
        for name in stage.BEFORE:
            write(out/'before'/name,(assets/name).read_text())
        write(out/'apps/blender/export.py','export.py')
        write(self.candidate,'new '+self.master.name)
        write(out/'reviewed.blend',self.candidate.read_text())
        for name in tool.FILES:
            write(out/'packages/assets'/name,'new '+name)
        inputs = [self.master,*root.glob('*.py'),*gis.glob('*.py'),*(gis/'generated').iterdir(),
                  district,d/'queue.json',d/'B_1.blend',d/'decisions/B_1.json',*(assets/n for n in stage.BEFORE)]
        steps = {'01-review':['--queue',batch,'B_1'],'02-export':['--','--map-only'],'04-walk':[],
                 '05-compare':['python','-B',str(gis/'test_fixture.py'),'--before',str(out/'before'),
                               '--assets',str(out/'packages/assets'),'--ids','B_1']}
        for name in steps:
            write(out/(name+'.log'),'ok')
        self.doc = dict(status='verified',mapOnly=True,batch=batch,revision='r2',ids=['B_1'],source=str(district),
                        commands=[dict(name=k,argv=v,returncode=0) for k,v in steps.items()],
                        inputSHA256={str(p):stage.sha(p) for p in inputs},reviewedSHA256=stage.sha(self.candidate),
                        filesSHA256={str(p.relative_to(out)):stage.sha(p) for p in out.rglob('*') if p.is_file()})
        write(out/'manifest.json',self.doc)

    def run_tool(self,*args):
        with redirect_stdout(io.StringIO()):
            tool.main([str(self.out),*args])

    def check_state(self,version='old'):
        for path in self.targets:
            self.assertEqual(path.read_text(),version+' '+path.name)
        self.assertTrue(self.candidate.is_file())
        self.assertFalse(any(self.home.rglob(tool.LOCK)))

    def test_dry_run_then_apply(self):
        before = {p:stage.sha(p) for p in self.home.rglob('*') if p.is_file()}
        self.run_tool()
        self.assertEqual(before,{p:stage.sha(p) for p in self.home.rglob('*') if p.is_file()})
        self.run_tool('--apply')
        self.check_state('new')
        self.assertEqual(self.archive.read_text(),'old '+self.master.name)
        with self.assertRaises(ValueError):
            self.run_tool('--apply')
        self.check_state('new')

    def test_reject_stale_or_incomplete_proof(self):
        for path in (self.archive,self.base/'daylight.json',self.candidate,self.draft/'district.blend',
                     self.draft/'renders/B_1/front.png',self.draft/'B_1.blend',self.draft/'queue.json',
                     self.out/'reviewed.blend',self.out/'packages/assets/stops.json',self.assets/'map.json',
                     self.assets/'daylight.json',self.master):
            with self.subTest(path=path):
                previous = path.read_bytes()
                path.write_bytes(previous+b' ')
                with self.assertRaises(ValueError):
                    self.run_tool('--apply')
                path.write_bytes(previous)
                self.check_state()
        self.candidate.unlink()
        with self.assertRaises(ValueError):
            self.run_tool('--apply')

    def test_manifest_and_approval(self):
        decision = self.draft/'decisions/B_1.json'
        for update in (dict(batch='20261216-next'),dict(mapOnly=False),dict(status='failed'),
                       dict(ids=['B_1','B_1']),dict(revision='r3'),dict(filesSHA256={}),dict(inputSHA256={}),
                       dict(commands=[]),dict(filesSHA256={**self.doc['filesSHA256'],'../escape':'x'})):
            with self.subTest(update=list(update)):
                write(self.out/'manifest.json',dict(self.doc,**update))
                with self.assertRaises((KeyError,ValueError)):
                    self.run_tool('--apply')
                self.check_state()
        write(decision,dict(tool.read(decision),result='held'))
        self.doc['inputSHA256'][str(decision)] = stage.sha(decision)
        write(self.out/'manifest.json',self.doc)
        with self.assertRaises(ValueError):
            self.run_tool('--apply')
        self.check_state()

    def test_refuse_symlinks_and_interrupted_reservation(self):
        for path in (self.master,self.assets/'Gwacheon.glb',self.candidate,self.out/'packages/assets/map.json'):
            original = path.with_suffix('.original')
            path.rename(original)
            path.symlink_to(original)
            with self.assertRaises(ValueError):
                self.run_tool('--apply')
            self.assertTrue(path.is_symlink())
            path.unlink()
            original.rename(path)
        write(self.assets/tool.LOCK/'old-map.json','saved')
        with self.assertRaises(FileExistsError):
            self.run_tool('--apply')
        self.assertEqual((self.assets/tool.LOCK/'old-map.json').read_text(),'saved')

    def test_change_during_preparation(self):
        copy = stage.copy_verified
        def change(src,dst):
            result = copy(src,dst)
            if src==self.master:
                self.candidate.write_text('changed')
            return result
        with patch.object(stage,'copy_verified',change), self.assertRaises(ValueError):
            self.run_tool('--apply')
        self.check_state()

    def test_exception_even_after_rename_rolls_back(self):
        rename = os.replace
        def interrupt(src,dst):
            rename(src,dst)
            if dst==self.assets/'Gwacheon.glb' and src.name.startswith('new-'):
                raise KeyboardInterrupt()
        with patch.object(tool.os,'replace',interrupt), self.assertRaises(KeyboardInterrupt):
            self.run_tool('--apply')
        self.check_state()

    def test_unrecoverable_destination_keeps_backups(self):
        rename = os.replace
        def fail(src,dst):
            if dst==self.assets/'Gwacheon.glb' or (dst==self.master and src.name.startswith('old-')):
                raise OSError('fixture storage failure')
            rename(src,dst)
        with patch.object(tool.os,'replace',fail), self.assertRaisesRegex(RuntimeError,'Rollback incomplete'):
            self.run_tool('--apply')
        self.assertEqual((self.root/tool.LOCK/('old-'+self.master.name)).read_text(),'old '+self.master.name)
        for path in self.targets[1:]:
            self.assertEqual(path.read_text(),'old '+path.name)
        with self.assertRaises(FileExistsError):
            self.run_tool('--apply')


if __name__=='__main__':
    main()
