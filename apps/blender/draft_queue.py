"""Build editable drafts in an isolated directory. No rendering, review or release."""
from pathlib import Path
import hashlib
import importlib
import json
import sys
import re
import shutil

ROOT=Path(__file__).resolve().parent
QUEUE=ROOT/'review-queue'
GIS=ROOT.parents[1]/'packages/gis'


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def batches():
    rows=json.loads((QUEUE/'batches.json').read_text())
    seen=set()
    for batch in rows.values():
        for _,_,keys in batch['sources']:
            if not keys or len(set(keys))!=len(keys) or seen.intersection(keys):
                raise ValueError('Duplicate or missing building assignment')
            seen.update(keys)
    return rows


class Draft:
    def __init__(self, name, revision):
        self.spec=batches()[name]
        self.name=name
        if not re.fullmatch('r[1-9][0-9]*',revision):
            raise ValueError('Use a new alphanumeric revision')
        self.path=QUEUE/name/revision
        self.font=QUEUE/name/'GwacheonSigns.ttf'
        self.inputs=[ROOT/'Gwacheon.blend',ROOT/'Gwacheon-Real.blend',self.font]
        self.entries={}
        for module,source,ids in self.spec['sources']:
            filename=GIS/(source+'-review.json')
            self.inputs.extend([ROOT/(module+'.py'),filename])
            docs=json.loads(filename.read_text())
            if set(ids)!=docs.keys():
                raise ValueError(f'{filename}: building IDs changed')
            for key in ids:
                row=docs[key]
                for field in ('url','limits','view','scope','date','note','otherViews','sign'):
                    if field not in row:
                        raise ValueError(f'{key}: missing field {field}')
                self.entries[key]=(module,row)
        self.path.mkdir(exist_ok=False)
        # Other building groups can still be in production. Track only the
        # recipe of this batch, the local modules loaded by the generator
        # and the GIS inputs that actually contribute to this city.
        self.inputs.extend(sorted((GIS/'generated').glob('*.json')))
        self.inputs.extend([ROOT/'daylight.py',GIS/'street-review.json',
                            GIS/'observed-details.json',GIS/'elevation-review.json'])
        self.dependencies()
        self.digests=self.fingerprints()

    def dependencies(self):
        for module in tuple(sys.modules.values()):
            file=getattr(module,'__file__',None)
            if not file or not file.endswith('.py'):continue
            p=Path(file).resolve()
            if p.parent in (ROOT,GIS) and p not in self.inputs:self.inputs.append(p)

    def fingerprints(self):
        return {str(p.relative_to(ROOT.parents[1])):sha(p) for p in sorted(set(self.inputs))}

    def modules(self):
        for key,(module,row) in self.entries.items():
            yield key,importlib.import_module(module).build,row

    def keep_meshes(self):
        # Use the authored geometry, UVs and original material assignments.
        # Re-evaluating text changes existing letters even with identical fonts.
        import bpy
        names=self.spec['keep']
        targets=[bpy.data.objects[name] for name in names]
        with bpy.data.libraries.load(str(ROOT/'Gwacheon-Real.blend'),link=False) as (_,loaded):
            loaded.objects=names[:]
        for target,original in zip(targets,loaded.objects):
            if original is None or original.get('buildingId')!=target['buildingId'] or original.location!=target.location:
                raise ValueError('Incompatible original object '+target.name)
            material=target.data.materials[0]
            target.data=original.data
            target.data.materials[0]=material
        bpy.data.batch_remove(ids=loaded.objects)
        bpy.data.orphans_purge(do_recursive=True)

    def write(self, meta):
        import bpy
        self.keep_meshes()
        city=self.path/'district.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(city),compress=True,copy=True,relative_remap=False)
        records=[]
        parts={key:[key] for key in self.entries}
        for ob in bpy.context.scene.objects:
            key=ob.get('buildingId')
            if key in parts and ob.get('layer') not in ('Equipment','Entry'):
                parts[key].append(ob.name)
        for key,names in parts.items():
            # Each draft opens independently, with metre units and packed textures.
            bpy.ops.wm.read_factory_settings(use_empty=True)
            scene=bpy.context.scene
            scene.unit_settings.system='METRIC'
            with bpy.data.libraries.load(str(city),link=False) as (_,loaded):
                loaded.objects=names
            for ob in loaded.objects:
                scene.collection.objects.link(ob)
            parent=bpy.data.objects[key]
            b=meta['buildings'][key]
            parent['source_id']=key
            parent['source_easting'],parent['source_northing']=b['centroid']
            parent.location=(0,0,0)
            bpy.context.view_layer.update()
            from mathutils import Vector, Matrix
            for child in parent.children:
                child.data.transform(Matrix.Translation(child.location))
                child.location=(0,0,0)
            for area in bpy.context.screen.areas:
                if area.type!='VIEW_3D':continue
                space=area.spaces.active
                view=space.region_3d
                view.view_perspective='ORTHO'
                view.view_location=Vector((0,0,b['height']*.45))
                view.view_distance=max(15,parent.dimensions.length*1.3)
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'
                space.clip_end=5000
            scene.view_layers[0].objects.active=parent
            parent.select_set(True)
            file=self.path/(key+'.blend')
            bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,copy=True,relative_remap=False)
            records.append(dict(id=key,address=b['address'],name=b['name'],file=file.name,sha256=sha(file),
                                status='pending',source=self.entries[key][0],limits=self.entries[key][1]['limits']))
        self.dependencies()
        digests=self.fingerprints()
        if any(digests[k]!=v for k,v in self.digests.items()) or self.spec!=batches()[self.name]:
            raise ValueError('Inputs changed while writing drafts. Rebuild in a new revision.')
        # Keep editable source and evidence with this revision. Never use a
        # later edit as the photo reference for a previously saved draft.
        snapshots=self.path/'sources'
        snapshots.mkdir()
        for p in set(self.inputs):
            if p.parent==ROOT and p.suffix=='.py' or p.parent==GIS or p==self.font:
                shutil.copyfile(p,snapshots/p.name)
        manifest=dict(batch=self.name,recipe=self.spec,inputs=digests,districtSHA256=sha(city),entries=records)
        manifest_path=self.path/'queue.json'
        tmp=self.path/'queue.tmp'
        tmp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
        tmp.replace(manifest_path)
