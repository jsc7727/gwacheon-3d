"""Reproduce facade changes outside the active review queue.

This is a scratch build using frozen GIS, style and font inputs. It creates no
approval, never writes a live source, and cannot be selected by approved_source.
"""
import argparse
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import subprocess
import shutil

from draft_queue import GIS, ROOT, QUEUE, batches, sha
from review_status import current, require, read
from stage_reviewed import copy_verified


def finite(value):
    return type(value) in (int,float) and abs(value)<=3.4028234663852886e38 and math.isfinite(value)


def affine(value,name):
    """Validate at Blender's storage precision, but do calculations in float64."""
    require(isinstance(value,list) and len(value)==4 and all(
        isinstance(row,list) and len(row)==4 and all(map(finite,row)) for row in value)
        and value[3]==[0,0,0,1],f'{name}: expected a finite affine 4x4 matrix')
    import numpy as np
    require(np.linalg.matrix_rank(np.asarray(value,dtype=np.float32)[:3,:3])==3,
            f'{name}: singular or ill-conditioned mesh transform')


def keep_changes(entries, keep):
    """One explicit translation or world transform per kept mesh of this ID."""
    require(isinstance(entries,dict) and isinstance(keep,(list,tuple)),'Invalid held recipe')
    moves,transforms={},{}
    for key,row in entries.items():
        require(isinstance(key,str) and re.fullmatch(r'B_[0-9]+',key) and isinstance(row,dict),
                f'Invalid trial entry {key}')
        for field,out in (('keepTranslationsM',moves),('keepTransformsM',transforms)):
            values=row.get(field,{})
            require(isinstance(values,dict),f'{key}: {field} must be an object')
            for name,value in values.items():
                require(isinstance(name,str) and name.startswith(key+'_') and keep.count(name)==1,
                        f'{key}: {field} must name one of its kept meshes: {name}')
                require(name not in moves and name not in transforms,
                        f'{name}: duplicate held transform')
                if field=='keepTranslationsM':
                    require(isinstance(value,list) and len(value)==3 and all(map(finite,value)),
                            f'{name}: expected three finite mesh offsets in metres')
                else:
                    affine(value,name)
                out[name]=value
    return moves,transforms


def keep_translations(entries, keep):
    return keep_changes(entries,keep)[0]


def keep_transforms(entries, keep):
    return keep_changes(entries,keep)[1]


def local_inverse(target,original,world):
    """For column vectors W=P @ I @ B, replace I by inv(P) @ M @ P @ I.

    I is the child's parent-inverse matrix. It retains shear when an oblique
    sign is scaled only across its width. Assigning matrix_world or basis
    would decompose that shear into location, rotation and scale. The basis
    stays untouched, so Draft.write can still bake the translation once.
    """
    import numpy as np
    from mathutils import Matrix
    parent=np.array(target.parent.matrix_world,dtype=float)
    prior=np.array(target.matrix_parent_inverse,dtype=float)
    affine(parent.tolist(),target.name+' parent')
    affine(prior.tolist(),target.name+' parent inverse')
    require(np.array_equal(prior,original.matrix_parent_inverse),
            f'{target.name}: parent inverse already changed')
    local=np.linalg.solve(parent,np.asarray(world,dtype=float)@parent@prior)
    # A homogeneous row may acquire tiny roundoff in the full linear solve.
    local[3]=[0,0,0,1]
    affine(local.tolist(),target.name+' local')
    return Matrix(local.tolist())


def shared(a,b):
    # Separate RNA wrappers can refer to the same Blender data block.
    return a is b or (hasattr(a,'as_pointer') and hasattr(b,'as_pointer')
                      and a.as_pointer()==b.as_pointer())


def coordinates(mesh):
    """Snapshot the shared vertex buffer without making another Blender mesh."""
    verts=mesh.vertices
    if hasattr(verts,'foreach_get'):
        from array import array
        coords=array('f',[0.])*(3*len(verts))
        verts.foreach_get('co',coords)
        return coords
    return tuple(tuple(getattr(v,'co',v)) for v in verts)


def apply_trial_translations(draft, targets, originals):
    """Run only inside the temporary generator, after the original mesh swap."""
    path=draft.path.resolve()
    spec=draft.spec
    require(spec.get('trialOnly') is True and path.name=='r1' and path.parent.name==draft.name
            and any(p.name.startswith('trial-') and p.parent.name=='refinements'
                    and p.parent.parent.name==draft.name for p in path.parents),
            'Kept transformations are restricted to held trial copies')
    names=spec['keep']
    rows={k:row for k,(_,row) in draft.entries.items()}
    moves,transforms=keep_changes(rows,names)
    require((moves or transforms) and moves==spec.get('keepTranslationsM',{})
            and transforms==spec.get('keepTransformsM',{}),'Changed held transformations')
    require(len(names)==len(targets)==len(originals),'Missing kept objects in trial')
    plan=[]
    for name,target,original in zip(names,targets,originals):
        if name not in moves and name not in transforms:continue
        owner=target.get('buildingId')
        require(original is not None and not shared(target,original) and target.name==name
                and re.fullmatch(re.escape(name)+r'(?:\.\d+)?',original.name)
                and owner in rows and name.startswith(owner+'_') and original.get('buildingId')==owner
                and target.parent is not None and target.parent.name==owner
                and target.type=='MESH' and shared(target.data,original.data) and len(target.data.vertices)>0
                and target.location==original.location,f'{name}: original mesh or owner not preserved')
        if name in transforms:
            attribute='matrix_parent_inverse'
            previous=target.matrix_parent_inverse.copy()
            value=local_inverse(target,original,transforms[name])
        else:
            attribute='location'
            previous=tuple(target.location)
            value=tuple(a+b for a,b in zip(previous,moves[name]))
            require(all(map(finite,value)),f'{name}: invalid translated location')
        plan.append((target,attribute,previous,value,original,tuple(original.location),
                     original.data,coordinates(original.data)))
    # Validate the entire plan before applying any changes. On an assignment
    # failure reset only the trial child objects, never the loaded originals.
    changed=[]
    try:
        for target,attribute,previous,value,original,position,mesh,vertices in plan:
            changed.append((target,attribute,previous))
            setattr(target,attribute,value)
            if attribute=='location':
                ok=all(math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-6)
                       for a,b in zip(target.location,value))
            else:
                ok=(target.matrix_parent_inverse==value and tuple(target.location)==position
                    and original.matrix_parent_inverse==previous)
            require(ok and shared(target.data,mesh) and shared(original.data,mesh)
                    and tuple(original.location)==position and coordinates(mesh)==vertices,
                    f'{target.name}: failed to preserve original data during trial transform')
    except Exception:
        for target,attribute,previous in reversed(changed):
            setattr(target,attribute,previous)
        raise


def trial_generator(source):
    """Return a modified string, never edit the source generator in place."""
    anchor='        bpy.data.batch_remove(ids=loaded.objects)\n'
    require(source.count(anchor)==1,'Unexpected keep_meshes implementation')
    hook=('        from held_drafts import apply_trial_translations\n'
          "        if self.spec.get('keepTransformsM'): bpy.context.view_layer.update()\n"
          '        apply_trial_translations(self, targets, loaded.objects)\n')
    return source.replace(anchor,hook+anchor)


def read_correction(path):
    """JSON's default last-key-wins rule would conceal a repeated edit."""
    def unique(pairs):
        values={}
        for key,value in pairs:
            require(key not in values,f'{path.name}: duplicate key {key}')
            values[key]=value
        return values
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique)


def trial(batch, tag, revisit=None, only=None):
    spec=batches()[batch]
    rows=list(current(batch,spec,True))
    if revisit is None:
        selected=[r['id'] for r in rows if r['status']=='held']
        if only is not None:
            require(only and len(only)==len(set(only)) and set(only)<=set(selected),
                    'Expected unique held IDs from the current batch')
            selected=[k for k in selected if k in only]
    else:
        require(only is None,'A revisit cannot also select held IDs')
        # An issue first seen in the published viewer can be reproduced on
        # its own. Never change or implicitly renew the existing decision.
        require(any(r['id']==revisit and r['status']=='approved' for r in rows),
                'Expected an approved building in the selected batch')
        selected=[revisit]
    parent=rows[0]['folder']
    base=QUEUE/batch/'refinements'
    dest=base/tag
    require(dest.parent==base and tag.startswith('trial-') and not dest.exists(), 'New trial folder required')
    require(selected and not spec['bankGrowth'],'No held building-only sources')
    sources=[]
    changes={}
    held_rows={}
    for module,record,keys in spec['sources']:
        ids=[k for k in keys if k in selected]
        if not ids:continue
        homes=[base/k for k in ids if (base/k/module).with_suffix('.py').exists()]
        require(len(homes)==1,'Provide one correction folder per affected source')
        code=homes[0]/(module+'.py')
        doc=homes[0]/(record+'-review.json')
        prior=read(GIS/doc.name)
        after=read_correction(doc)
        require(set(keys)==prior.keys()==after.keys() and all(prior[k]==after[k] for k in keys if k not in ids),
                'Changes outside selected IDs')
        held_rows.update({k:after[k] for k in ids})
        changes[code.name]=code
        changes[doc.name]=doc
        sources.append([module,record,ids])
    keep=[n for n in spec['keep'] if any(n.startswith(key+'_') for key in selected)]
    require(set(held_rows)==set(selected),'Missing held evidence')
    moves,transforms=keep_changes(held_rows,keep)
    recipe=dict(sources=sources,keep=keep,bankGrowth=False)
    if moves or transforms or revisit is not None or only is not None:
        recipe['trialOnly']=True
        if moves:recipe['keepTranslationsM']=moves
        if transforms:recipe['keepTransformsM']=transforms
    inputs={str(p.relative_to(base)):sha(p) for p in changes.values()}
    dest.mkdir()
    with TemporaryDirectory(dir=dest) as tmp:
        work=Path(tmp)
        tools=work/'apps/blender'
        gis=work/'packages/gis'
        q=tools/'review-queue'
        scope=q/batch
        scope.mkdir(parents=True)
        gis.mkdir(parents=True)
        (work/'packages/assets').mkdir()
        for script in ROOT.glob('*.py'):
            if (moves or transforms) and script.name=='draft_queue.py':
                with (tools/script.name).open('x',encoding='utf-8') as out:
                    out.write(trial_generator(script.read_text(encoding='utf-8')))
            else:
                copy_verified(changes.get(script.name,script),tools/script.name)
        for record in [*GIS.glob('*.json'),*GIS.glob('*.py')]:
            if record.name in changes:
                names=next(ids for module,n,ids in sources if record.name==n+'-review.json')
                d=read_correction(changes[record.name])
                (gis/record.name).write_text(json.dumps({k:d[k] for k in names},ensure_ascii=False,indent=2)+'\n')
            else:
                copy_verified(record,gis/record.name)
        for tree in ('generated','source'):
            shutil.copytree(GIS/tree,gis/tree)
        shutil.copytree(GIS.parent/'assets/pbr',work/'packages/assets/pbr')
        for name in ('Gwacheon.blend','Gwacheon-Real.blend','blender.mjs'):
            copy_verified(ROOT/name,tools/name)
        copy_verified(QUEUE/batch/'GwacheonSigns.ttf',scope/'GwacheonSigns.ttf')
        (q/'batches.json').write_text(json.dumps({batch:recipe},indent=2)+'\n')
        with (dest/'build.log').open('x') as out:
            result=subprocess.run(['node','blender.mjs','drafts',batch,'r1'],cwd=tools,stdout=out,stderr=subprocess.STDOUT)
        require(result.returncode==0,'Trial failed, see '+str(dest/'build.log'))
        require(all(sha(base/k)==d for k,d in inputs.items()),'Changed source during trial')
        (scope/'r1').rename(dest/'copies')
        manifest=dest/'copies/queue.json'
        saved=read(manifest)
        require([e['id'] for e in saved['entries']]==selected,'Unexpected trial IDs')
        require(saved['recipe']==recipe,'Trial recipe changed')
        report=dict(batch=batch,baseline=parent.name,priorManifest=sha(parent/'queue.json'),
                    ids=selected,inputs=inputs,manifest=sha(manifest),status='trial-only',approved=False)
        if revisit is not None:
            report['priorDecisionSHA256']=sha(parent/'decisions'/(revisit+'.json'))
        if only is not None:
            report['heldDecisions']={k:sha(parent/'decisions'/(k+'.json')) for k in selected}
        if moves:
            report['keepTranslationsM']=moves
        if transforms:
            report['keepTransformsM']=transforms
        (dest/'trial.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('Trial only:',dest,selected)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch',choices=batches())
    parser.add_argument('tag')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--revisit',metavar='B_ID',help='Isolate a correction for one previously reviewed building')
    mode.add_argument('--only',nargs='+',metavar='B_ID',help='Build only the selected held corrections in review order')
    args=parser.parse_args()
    trial(args.batch,args.tag,args.revisit,args.only)
