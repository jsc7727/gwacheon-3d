"""Blender-free tests of the isolated held-copy hook and its guard rails."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase,main
from unittest.mock import patch
import copy
import json
import shutil
import sys

import held_drafts as held

ID='B_3552'
BATCH='20261216-street'
FRAME=ID+'_Detail_Frame'
TEXT=ID+'_Sign_Obsidian'
OFFSETS={FRAME:[0,0,-2.51],TEXT:[0,0,-2.51]}
GENERATOR=Path(__file__).with_name('draft_queue.py')


class MeshObject:
    def __init__(self,name,material):
        self.name=name
        self.location=(11.,-22.,.25)
        self.type='MESH'
        self.parent=SimpleNamespace(name=ID)
        self.owner=ID
        self.data=SimpleNamespace(vertices=[(2,4,6),(1,3,5),(1,2,3)],
                                  uv_layers=[(0.,.3)],materials=[material])

    def get(self,key):
        return self.owner if key=='buildingId' else None

    def __getitem__(self,key):
        if key!='buildingId':raise KeyError(key)
        return self.owner


class TranslationTests(TestCase):
    def test_validation(self):
        self.assertEqual(held.keep_translations({ID:{}},[]),{})
        for name,delta in ((TEXT,[1,2]),(TEXT,[0,1,2,3]),(TEXT,[True,1,2]),
                           (TEXT,[0,1,'-2.51']),(TEXT,[0,1,None]),(TEXT,None),
                           (TEXT,[0,0,float('inf')]),(TEXT,[0,float('nan'),0]),
                           (TEXT,[1e39,0,0]),('B_35520_Sign_Obsidian',[0,0,1]),
                           ('B_9110_Detail_Frame',[0,0,1])):
            with self.subTest(name=name,delta=delta),self.assertRaises(ValueError):
                held.keep_translations({ID:{'keepTranslationsM':{name:delta}}},[name])
        for value,keep in ((OFFSETS,[TEXT]),(OFFSETS,[TEXT,TEXT,FRAME]),([],[]),(None,[])):
            with self.subTest(value=value),self.assertRaises(ValueError):
                held.keep_translations({ID:{'keepTranslationsM':value}},keep)

    def test_bad_template_never_silently_omits_move(self):
        source=GENERATOR.read_text()
        for broken in ('',source+source):
            with self.assertRaises(ValueError):held.trial_generator(broken)

    def test_no_partial_move_on_bad_target_or_context(self):
        for error in ('live','marker','parent','owner','mesh','entries','empty'):
            with self.subTest(error=error):
                spec=dict(keep=[FRAME,TEXT],trialOnly=True,keepTranslationsM=OFFSETS)
                draft=SimpleNamespace(name=BATCH,spec=spec,
                    path=Path(BATCH)/'refinements/trial-test/tmp/apps/blender/review-queue'/BATCH/'r1',
                    entries={ID:('shop',dict(keepTranslationsM=copy.deepcopy(OFFSETS)))})
                targets=[MeshObject(name,'city')for name in spec['keep']]
                originals=[copy.copy(ob)for ob in targets]
                if error=='live':draft.path=held.QUEUE/BATCH/'r1'
                if error=='marker':spec['trialOnly']=False
                if error=='parent':targets[1].parent=SimpleNamespace(name='B_9110')
                if error=='owner':originals[1].owner='B_9110'
                if error=='mesh':targets[1].data=MeshObject(TEXT,'new').data
                if error=='entries':draft.entries[ID][1]['keepTranslationsM'][TEXT][2]=0
                if error=='empty':targets[1].data.vertices=[]
                with self.assertRaises(ValueError):
                    held.apply_trial_translations(draft,targets,originals)
                self.assertEqual([ob.location for ob in targets],[(11.,-22.,.25)]*2)

    def test_generator_keeps_original_vertices_uv_and_material_slot(self):
        source=GENERATOR.read_text()
        with TemporaryDirectory() as tmp:
            base=Path(tmp)/BATCH/'refinements/trial-copy/tmp/apps/blender'
            base.mkdir(parents=True)
            ns={'__file__':str(base/'draft_queue.py')}
            exec(compile(held.trial_generator(source),ns['__file__'],'exec'),ns)
            draft=ns['Draft'].__new__(ns['Draft'])
            draft.name=BATCH
            draft.path=base/'review-queue'/BATCH/'r1'
            other=ID+'_Detail_Stone'
            names=[TEXT,FRAME,other]
            draft.spec=dict(keep=names,trialOnly=True,keepTranslationsM=OFFSETS)
            draft.entries={ID:('shop',dict(keepTranslationsM=OFFSETS))}
            targets={n:MeshObject(n,'city') for n in names}
            originals={n:MeshObject(n,'authored') for n in names}
            snapshot=copy.deepcopy(originals)
            @contextmanager
            def load(path,link):
                self.assertFalse(link)
                data=SimpleNamespace()
                yield None,data
                data.objects=[originals[n]for n in data.objects]
            bpy=SimpleNamespace(data=SimpleNamespace(objects=targets,
                libraries=SimpleNamespace(load=load),batch_remove=lambda ids:None,
                orphans_purge=lambda do_recursive:None))
            with patch.dict(sys.modules,{'bpy':bpy}):
                draft.keep_meshes()
            for name,ob in targets.items():
                self.assertIs(ob.data,originals[name].data)
                self.assertEqual(ob.data.vertices,snapshot[name].data.vertices)
                self.assertEqual(ob.data.uv_layers,snapshot[name].data.uv_layers)
                self.assertEqual(ob.data.materials,['city'])
                self.assertEqual(originals[name].location,snapshot[name].location)
                self.assertEqual(ob.location,(11.,-22.,.25 if name==other else .25-2.51))
        self.assertEqual(GENERATOR.read_text(),source)


# Scale along an oblique wall direction, then rotate/translate the sign.
# Off-diagonal shear cannot be represented by object.scale alone.
WORLD=[[.64,.11,0.,-21.25],[-.37,.60,0.,13.1],[0.,0.,1.,-.2],[0.,0.,0.,1.]]
IDENTITY=[[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]]


class MatrixTests(TestCase):
    def setUp(self):
        # Mirror mathutils.Matrix's float storage without requiring Blender.
        import numpy as np
        self.np=np
        self.enterContext(patch.dict(sys.modules,{'mathutils':SimpleNamespace(
            Matrix=lambda value:np.array(value,dtype=np.float32).tolist())}))

    def fixture(self):
        moves={FRAME:[.5,0.,-1.]}
        transforms={TEXT:copy.deepcopy(WORLD)}
        changes=dict(keepTranslationsM=moves,keepTransformsM=transforms)
        draft=SimpleNamespace(name=BATCH,
            path=Path(BATCH)/'refinements/trial-transform/tmp/apps/blender/review-queue'/BATCH/'r1',
            spec=dict(keep=[FRAME,TEXT],trialOnly=True,**changes),
            entries={ID:('shop',copy.deepcopy(changes))})
        targets=[MeshObject(n,'city') for n in draft.spec['keep']]
        for target in targets:
            target.matrix_parent_inverse=copy.deepcopy(IDENTITY)
            target.parent.matrix_world=[[0.,-1.,0.,167.375],[1.,0.,0.,-221.875],
                                        [0.,0.,1.,6.9875245],[0.,0.,0.,1.]]
        originals=[copy.copy(ob) for ob in targets]
        for original in originals:original.name+='.001'
        return draft,targets,originals

    def test_matrix_validation(self):
        def parse(value,name=TEXT,keep=None):
            return held.keep_transforms({ID:{'keepTransformsM':{name:value}}},
                                        [name] if keep is None else keep)
        self.assertEqual(parse(WORLD),{TEXT:WORLD})
        for bad in (None,{},True,1.,[1,2,3],WORLD[:3],WORLD+[WORLD[-1]],
                    [WORLD[0][:-1],*WORLD[1:]], [WORLD[0],*WORLD[:3]],
                    [*WORLD[:3],[0,0,1,1]],[*WORLD[:3],[0,0,0,2]],
                    [WORLD[0],WORLD[0],*WORLD[2:]]):
            with self.subTest(value=bad),self.assertRaises(ValueError):parse(bad)
        for val in (True,False,None,'5',1.e39,10**500,float('nan'),float('inf'),-float('inf')):
            mat=copy.deepcopy(WORLD)
            mat[1][2]=val
            with self.subTest(number=val),self.assertRaises(ValueError):parse(mat)
        for name,keep in ((TEXT,[]),(TEXT,[TEXT,TEXT]),('B_35520_Sign_Obsidian',None),
                          ('B_9110_Sign_Frame',None),(123,None)):
            with self.subTest(name=name,keep=keep),self.assertRaises(ValueError):
                parse(WORLD,name,keep)
        for value in ([],None,0):
            with self.assertRaises(ValueError):
                held.keep_transforms({ID:{'keepTransformsM':value}},[])
        with self.assertRaises(ValueError):
            held.keep_changes({ID:{'keepTransformsM':{TEXT:WORLD},
                                   'keepTranslationsM':{TEXT:[0,0,0]}}},[TEXT])

    def test_affine_in_parent_space_bakes_once_and_preserves_shared_geometry(self):
        np=self.np
        draft,targets,originals=self.fixture()
        child=targets[1]
        # A non-identity existing inverse must be composed, not overwritten.
        child.matrix_parent_inverse[1][3]=1.125
        initial=copy.deepcopy(originals)
        data=originals[1].data
        parent=np.array(child.parent.matrix_world)
        previous=np.array(child.matrix_parent_inverse)
        basis=np.eye(4)
        basis[:3,3]=child.location
        vertices=np.array([(*v,1.) for v in data.vertices]).T
        expected=np.array(WORLD)@parent@previous@basis@vertices
        held.apply_trial_translations(draft,targets,originals)
        inverse=np.array(child.matrix_parent_inverse)
        np.testing.assert_allclose(parent@inverse@basis@vertices,expected,rtol=0,atol=2e-5)
        # Draft.write resets the GIS origin and bakes only child.location.
        baked=vertices.copy()
        baked[:3]+=np.array(child.location)[:,None]
        np.testing.assert_allclose(inverse@baked,np.linalg.solve(parent,expected),rtol=0,atol=2e-5)
        self.assertEqual(child.location,initial[1].location)
        self.assertIs(child.data,data)
        self.assertEqual(targets[0].location,(11.5,-22.,-.75))
        for original,saved,ob in zip(originals,initial,targets):
            self.assertEqual(original.location,saved.location)
            self.assertEqual(original.matrix_parent_inverse,saved.matrix_parent_inverse)
            self.assertIs(original.data,ob.data)
            self.assertEqual(original.data,saved.data)

    def test_reject_invalid_second_target_before_any_move(self):
        for case in ('owner','shared','singular','changed','name','duplicate','parent','live'):
            with self.subTest(case=case):
                draft,targets,originals=self.fixture()
                if case=='owner':originals[1].owner='B_3114'
                if case=='shared':targets[1].data=copy.deepcopy(originals[1].data)
                if case=='singular':targets[1].parent.matrix_world[2][2]=0.
                if case=='changed':draft.spec['keepTransformsM'][TEXT][0][3]=999.
                if case=='name':originals[1].name=FRAME+'.001'
                if case=='duplicate':draft.entries[ID][1]['keepTranslationsM'][TEXT]=[0,0,0]
                if case=='parent':targets[1].parent.name='B_35520'
                if case=='live':draft.path=held.QUEUE/BATCH/'r1'
                with self.assertRaises(ValueError):
                    held.apply_trial_translations(draft,targets,originals)
                self.assertEqual(targets[0].location,originals[0].location)
                self.assertEqual(targets[1].matrix_parent_inverse,IDENTITY)

    def test_matrix_only_trial_generator_and_no_double_application(self):
        draft,targets,originals=self.fixture()
        draft.spec.pop('keepTranslationsM')
        draft.entries[ID][1].pop('keepTranslationsM')
        source=GENERATOR.read_text()
        ns={'__file__':str(GENERATOR)}
        exec(compile(held.trial_generator(source),str(GENERATOR),'exec'),ns)
        @contextmanager
        def load(path,link):
            data=SimpleNamespace()
            yield None,data
            data.objects=originals
        updates=[]
        bpy=SimpleNamespace(context=SimpleNamespace(
            view_layer=SimpleNamespace(update=lambda:updates.append(True))),
            data=SimpleNamespace(objects={t.name:t for t in targets},
                libraries=SimpleNamespace(load=load),batch_remove=lambda ids:None,
                orphans_purge=lambda do_recursive:None))
        with patch.dict(sys.modules,{'bpy':bpy}):
            ns['Draft'].keep_meshes(draft)
        self.assertEqual(updates,[True])
        self.assertEqual(targets[0].matrix_parent_inverse,IDENTITY)
        changed=copy.deepcopy(targets[1].matrix_parent_inverse)
        self.assertNotEqual(changed,IDENTITY)
        self.assertIs(targets[1].data,originals[1].data)
        with self.assertRaises(ValueError):held.apply_trial_translations(draft,targets,originals)
        self.assertEqual(targets[1].matrix_parent_inverse,changed)
        self.assertEqual(GENERATOR.read_text(),source)


class IsolatedTrialTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        tools=root/'apps/blender'
        gis=root/'packages/gis'
        queue=tools/'review-queue'
        self.base=queue/BATCH/'refinements'
        home=self.base/ID
        prior=queue/BATCH/'r1'
        for path in (home,prior,gis/'generated',gis/'source',gis.parent/'assets/pbr'):
            path.mkdir(parents=True)
        for n in ('Gwacheon.blend','Gwacheon-Real.blend','blender.mjs','shop.py'):
            (tools/n).write_bytes(b'baseline')
        self.generator=tools/'draft_queue.py'
        shutil.copyfile(GENERATOR,self.generator)
        (prior/'queue.json').write_text('{}')
        (prior.parent/'GwacheonSigns.ttf').write_bytes(b'font')
        (home/'shop.py').write_text('# correction')
        (gis/'shop-review.json').write_text(json.dumps({ID:{},'B_9110':{}}))
        self.doc=home/'shop-review.json'
        self.spec=dict(sources=[['shop','shop',['B_9110',ID]]],
                       keep=[TEXT,FRAME,'B_9110_Detail_Frame'],bankGrowth=False)
        rows=[dict(id='B_9110',status='approved',folder=prior),dict(id=ID,status='held',folder=prior)]
        for name,val in dict(ROOT=tools,GIS=gis,QUEUE=queue,batches=lambda:{BATCH:self.spec},
                             current=lambda *args:rows,copy_verified=shutil.copyfile).items():
            self.enterContext(patch.object(held,name,val))

    def test_trial_scope_and_unchanged_legacy_trial(self):
        for i,(moves,transforms) in enumerate(((OFFSETS,{}),({},{}),({},{TEXT:WORLD}),
                                              ({FRAME:OFFSETS[FRAME]},{TEXT:WORLD}))):
            row={'keepTranslationsM':moves} if moves else {}
            if transforms:row['keepTransformsM']=transforms
            self.doc.write_text(json.dumps({ID:row,'B_9110':{}}))
            def fake_build(args,cwd,**kwargs):
                queue=cwd/'review-queue'
                spec=held.read(queue/'batches.json')[BATCH]
                self.assertEqual(spec['keep'],[TEXT,FRAME])
                self.assertEqual(spec.get('keepTranslationsM',{}),moves)
                self.assertEqual(spec.get('keepTransformsM',{}),transforms)
                self.assertEqual(spec.get('trialOnly',False),bool(row))
                self.assertEqual(held.read(cwd.parents[1]/'packages/gis/shop-review.json'),{ID:row})
                generated=(cwd/'draft_queue.py').read_text()
                self.assertEqual(generated,held.trial_generator(GENERATOR.read_text()) if row else GENERATOR.read_text())
                folder=queue/BATCH/'r1'
                folder.mkdir()
                (folder/'queue.json').write_text(json.dumps(dict(recipe=spec,entries=[dict(id=ID)])))
                return SimpleNamespace(returncode=0)
            with patch.object(held.subprocess,'run',side_effect=fake_build):
                held.trial(BATCH,f'trial-{i}')
            report=held.read(self.base/f'trial-{i}/trial.json')
            self.assertEqual(report.get('keepTranslationsM',{}),moves)
            self.assertEqual(report.get('keepTransformsM',{}),transforms)
            self.assertEqual(report['status'],'trial-only')
            self.assertFalse(report['approved'])
            self.assertEqual(self.generator.read_bytes(),GENERATOR.read_bytes())

    def test_duplicate_json_change_rejected_before_build(self):
        entry=json.dumps({TEXT:WORLD})
        self.doc.write_text('{"B_9110":{},"'+ID+'":{"keepTransformsM":'+entry+
                            ',"keepTransformsM":'+entry+'}}')
        with patch.object(held.subprocess,'run') as launch, self.assertRaises(ValueError):
            held.trial(BATCH,'trial-duplicate')
        launch.assert_not_called()
        self.assertFalse((self.base/'trial-duplicate').exists())

    def test_nonheld_change_rejected_before_build(self):
        self.doc.write_text(json.dumps({ID:{},'B_9110':{'keepTranslationsM':OFFSETS}}))
        with patch.object(held.subprocess,'run') as launch, self.assertRaises(ValueError):
            held.trial(BATCH,'trial-rejected')
        launch.assert_not_called()
        self.assertFalse((self.base/'trial-rejected').exists())

    def test_held_selection_is_exclusive_and_cannot_renew_a_decision(self):
        self.doc.write_text(json.dumps({ID: {'note': 'correction'}, 'B_9110': {}}))
        prior=self.base.parent/'r1/decisions'
        prior.mkdir()
        decision=prior/(ID+'.json')
        decision.write_text('{"result":"held"}')
        original=held.sha(decision)
        def build(args,cwd,**kwargs):
            queue=cwd/'review-queue'
            spec=held.read(queue/'batches.json')[BATCH]
            self.assertTrue(spec['trialOnly'])
            self.assertEqual(spec['sources'],[['shop','shop',[ID]]])
            self.assertEqual(spec['keep'],[TEXT,FRAME])
            folder=queue/BATCH/'r1'
            folder.mkdir()
            (folder/'queue.json').write_text(json.dumps(dict(recipe=spec,entries=[dict(id=ID)])))
            return SimpleNamespace(returncode=0)
        with patch.object(held.subprocess,'run',side_effect=build) as launch:
            for selection in ([],[ID,ID],['B_9110'],[ID,'B_0000']):
                with self.assertRaises(ValueError):
                    held.trial(BATCH,'trial-bad',only=selection)
            with self.assertRaises(ValueError):
                held.trial(BATCH,'trial-bad',revisit='B_9110',only=[ID])
            launch.assert_not_called()
            held.trial(BATCH,'trial-held',only=[ID])
        report=held.read(self.base/'trial-held/trial.json')
        self.assertFalse(report['approved'])
        self.assertEqual(report['heldDecisions'],{ID:original})
        self.assertEqual(held.sha(decision),original)

    def test_revisit_is_an_unapproved_copy_of_only_one_approved_id(self):
        key='B_9110'
        home=self.base/key
        home.mkdir()
        (home/'shop.py').write_text('# candidate')
        (home/'shop-review.json').write_text(json.dumps({key:{'note':'test'},ID:{}}))
        prior=self.base.parent/'r1/decisions'
        prior.mkdir()
        decision=prior/(key+'.json')
        decision.write_text('{"result":"approved"}')
        original=held.sha(decision)
        def build(args,cwd,**kwargs):
            queue=cwd/'review-queue'
            spec=held.read(queue/'batches.json')[BATCH]
            self.assertTrue(spec['trialOnly'])
            self.assertEqual(spec['sources'],[['shop','shop',[key]]])
            self.assertEqual(spec['keep'],[key+'_Detail_Frame'])
            self.assertEqual(held.read(cwd.parents[1]/'packages/gis/shop-review.json'),{key:{'note':'test'}})
            folder=queue/BATCH/'r1'
            folder.mkdir()
            (folder/'queue.json').write_text(json.dumps(dict(recipe=spec,entries=[dict(id=key)])))
            return SimpleNamespace(returncode=0)
        with patch.object(held.subprocess,'run',side_effect=build) as launch:
            for invalid in (ID, 'B_999999', '..'):
                with self.assertRaises(ValueError):
                    held.trial(BATCH,'trial-invalid',invalid)
            launch.assert_not_called()
            held.trial(BATCH,'trial-candidate',key)
        report=held.read(self.base/'trial-candidate/trial.json')
        self.assertFalse(report['approved'])
        self.assertEqual(report['priorDecisionSHA256'],original)
        self.assertEqual(held.sha(decision),original)


if __name__=='__main__':main()
