"""B_8805 lifecycle on synthetic temporary inputs. Never run an external process."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import json
import shutil
import material_recheck as m

GENERATE = m.generate


class Review(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)/'apps/blender'
        gis = Path(tmp.name)/'packages/gis'
        base = root/'review-queue'/m.PARENT
        folder = base/'rechecks/r4'
        trial = base/'refinements/trial-cafe-01'
        old = base/'r3'
        field = root/'field.json'
        self.enterContext(patch.multiple(m, ROOT=root, GIS=gis, BASE=base, OLD=old, TRIAL=trial,
                          BASELINE=base/'rechecks/baseline', FOLDER=folder, PATCH=trial.parent/m.KEY, FIELD=field))
        for directory in (trial/'copies',old/m.RENDERS,old/'sources',old/'decisions',m.PATCH,m.BASELINE,
                          trial/m.RENDERS,gis,gis.parent/'assets',root/'studies/real/lanes-review'):
            directory.mkdir(parents=True,exist_ok=True)
        for name in ('material_recheck.py','draft_queue.py','blender.mjs','review_views.py','render_angles.py',
                     'street_render.py','studies/real/lanes-review/rebuild.py'):
            (root/name).write_text(name)
        (gis/'test_spring_materials.py').write_text('fake')
        baseline = {}
        for name in (m.MASTER,'Gwacheon.blend','Gwacheon.glb','map.json','daylight.json','walk.json',
                     'walk-grid.bin','stops.json'):
            ((root if name.endswith('.blend') else gis.parent/'assets')/name).write_text(name)
            (m.BASELINE/name).write_text(name)
            baseline[name] = m.sha(m.BASELINE/name)
        m.write(m.BASELINE/'sha256.json',baseline)
        self.prior = [dict(id=key,folder=old,status='approved') for key in [m.KEY,'B_8804',*map(str,range(10))]]
        self.enterContext(patch.object(m,'batches',return_value={m.PARENT:{}}))
        self.enterContext(patch.object(m,'current',return_value=self.prior))
        for entry in self.prior:
            m.write(old/'decisions'/(entry['id']+'.json'),dict(renders={},sha256='old',districtSHA256='old'))
        m.write(old/'queue.json',{})
        for name in ('district.blend',m.KEY+'.blend'):
            (old/name).write_text('original')
            (trial/'copies'/name).write_text('trial')
        m.write(field,dict(records={m.KEY:dict(photos=[],views=[])}))
        row = dict(note='조절한 재질 시험 사본이다.',photos=[],additionalStreetViews=[],reviewQueue={})
        for dest in (old/'sources',m.PATCH):
            m.write(dest/m.DOC,{m.KEY:row,'B_8804':{}})
        (m.PATCH/m.CODE).write_text('code')
        inputs = {m.KEY+'/'+name:m.sha(m.PATCH/name) for name in (m.CODE,m.DOC)}
        m.write(old/m.RENDERS/'cameras.json',{str(i):[i] for i in range(7)})
        m.write(trial/m.RENDERS/'cameras.json',dict(leaves=[8],tiles=[9]))
        m.write(trial/'copies/queue.json',dict(inputs={'apps/blender/'+m.CODE:'','packages/gis/'+m.DOC:''},
                                             entries=[dict(sha256='test')],districtSHA256='test'))
        m.write(trial/'trial.json',dict(approved=False,status='trial-only',ids=[m.KEY],
                priorManifest=m.sha(old/'queue.json'),priorDecisionSHA256=m.sha(old/m.DECISION),
                manifest=m.sha(trial/'copies/queue.json'),inputs=inputs))
        self.original = trial/m.RENDERS/'tiles.png'
        self.original.write_bytes(b'\x89PNG\r\n\x1a\nold')
        m.write(trial/'checks.json',dict(sha256={str(self.original.relative_to(trial)):m.sha(self.original)}))
        self.enterContext(patch.object(m,'PINS',{p:m.sha(p) for p in (field,trial/'trial.json',trial/'checks.json')}))
        self.enterContext(patch.object(m,'generate',side_effect=self.generate))
        self.enterContext(patch.object(m.subprocess,'run',side_effect=self.materials))
        self.assertEqual(m.create(),'pending')
        self.renders = folder/m.RENDERS
        self.renders.mkdir(parents=True)
        views = m.read(folder/'recheck.json')['views']
        m.write(self.renders/'cameras.json',views)
        for name in views:
            (self.renders/(name+'.png')).write_bytes(b'\x89PNG\r\n\x1a\n'+name.encode())

    def generate(self,path,docs):
        source = path/'sources'
        source.mkdir()
        m.write(source/m.DOC,docs)
        (source/m.CODE).write_bytes((m.PATCH/m.CODE).read_bytes())
        entry = dict(id=m.KEY,file=m.KEY+'.blend',status='pending',source='spring_village')
        for name in (entry['file'],'district.blend'):
            (path/name).write_text('fresh '+name)
        entry['sha256'] = m.sha(path/entry['file'])
        inputs = {'apps/blender/'+m.CODE:m.sha(source/m.CODE),'packages/gis/'+m.DOC:m.sha(source/m.DOC)}
        m.write(path/'queue.json',dict(entries=[entry],recipe=m.RECIPE,batch=m.PARENT,inputs=inputs,
                                        districtSHA256=m.sha(path/'district.blend')))
        return path

    def materials(self,args,**kw):
        self.assertEqual(args[:4],[m.GIS/'.venv/bin/python','-B',m.GIS/'test_spring_materials.py','--candidate'])
        p = args[4]
        doc = dict(id=m.KEY,candidate=str(p),candidateProvenance='queue-and-sources',
                   candidateSHA256=m.sha(p),trialSHA256=m.sha(m.TRIAL/'copies'/p.name),
                   referenceSHA256=m.sha(m.OLD/p.name))
        return m.subprocess.CompletedProcess(args,0,stdout=json.dumps(doc))

    def approve(self):
        m.record('approved','검토 완료',[self.renders])

    def test_private_generator_project(self):
        for path in (m.GIS/'generated',m.GIS/'source',m.GIS.parent/'assets/pbr'):
            path.mkdir()
        (m.BASE/'GwacheonSigns.ttf').write_text('font')
        (m.ROOT/m.CODE).write_text('original')
        m.write(m.GIS/m.DOC,{'old':{}})
        docs,_ = m.evidence()
        with patch('stage_reviewed.copy_verified',side_effect=shutil.copyfile), patch.object(m.subprocess,'run') as run:
            path = GENERATE(m.BASE/'temporary',docs)
        self.assertEqual(path.name,'r4')
        cwd = run.call_args.kwargs['cwd']
        self.assertEqual(run.call_args.args[0],['node','blender.mjs','drafts',m.PARENT,'r4'])
        self.assertEqual(m.read(cwd/'review-queue/batches.json'),{m.PARENT:m.RECIPE})
        self.assertEqual((cwd/m.CODE).read_text(),'code')
        self.assertEqual((m.ROOT/m.CODE).read_text(),'original')
        self.assertEqual(m.read(m.BASE/'temporary/packages/gis'/m.DOC),docs)
        self.assertEqual(m.read(m.GIS/m.DOC),{'old':{}})

    def test_single_use_and_scope(self):
        self.assertEqual(m.check(),'pending')
        with self.assertRaises(ValueError): m.create()
        with self.assertRaises(ValueError): m.approved_source({m.KEY})
        self.approve()
        self.assertEqual(m.approved_source({m.KEY}),m.FOLDER/'district.blend')
        for keys in (set(),{'B_8804'},{'B_8804',m.KEY},[m.KEY,m.KEY]):
            with self.assertRaises(ValueError): m.approved_source(keys)
        with self.assertRaises(FileExistsError): self.approve()
        (m.ROOT/m.MASTER).write_text('new release')
        self.assertEqual(m.check(),'approved')
        with self.assertRaises(ValueError): m.approved_source({m.KEY})

    def test_invalid_approval_and_hold(self):
        for note,imgs in [(' ',[self.renders]),('ok',[]),('ok',[self.renders/'tiles.png']),('ok',[self.original])]:
            with self.assertRaises(ValueError): m.record('approved',note,imgs)
        (self.renders/'tiles.png').write_bytes(self.original.read_bytes())
        with self.assertRaises(ValueError): self.approve()
        m.record('held','보류',[])
        self.assertEqual(m.check(),'held')
        with self.assertRaises(ValueError): m.approved_source({m.KEY})

    def test_tampered_input(self):
        self.approve()
        for file in (m.PATCH/m.CODE,m.FIELD,m.FOLDER/'queue.json',m.FOLDER/'recheck.json',
                     m.FOLDER/'district.blend',m.FOLDER/(m.KEY+'.blend'),m.FOLDER/'sources'/m.DOC,
                     self.original,self.renders/'tiles.png',self.renders/'cameras.json',
                     m.OLD/'decisions/B_8804.json',m.BASELINE/'sha256.json',m.GIS/'test_spring_materials.py'):
            original = file.read_bytes()
            with self.subTest(file=file), self.assertRaises(ValueError):
                file.write_bytes(b'changed')
                m.approved_source({m.KEY})
            file.write_bytes(original)
        self.prior[-1]['status'] = 'held'
        with self.assertRaises(ValueError): m.approved_source({m.KEY})


if __name__=='__main__':
    main()
