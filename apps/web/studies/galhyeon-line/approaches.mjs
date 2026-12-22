// Read only the pending A1/A2 model. No network, city updates or GLB conversion.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {Matrix4} from 'three'

const sha=b=>createHash('sha256').update(b).digest('hex')
const close=(a,b)=>Array.isArray(a)&&a.length===b.length&&
  a.every((v,i)=>Number.isFinite(v)&&Math.abs(v-b[i])<.0001)

export function appendApproaches(dir,folder,meta,piers,grouped,materials){
  const raw=readFileSync(join(dir,'geometry.json'))
  const model=JSON.parse(raw)
  const parent=JSON.parse(readFileSync(join(folder,'city/context.json'),'utf8'))
  assert(parent.span==='A1-A2'&&parent.estimate&&!parent.approved&&!parent.applied)
  assert.equal(parent.packedSHA256,model.parentSHA256,'Geometry belongs to a different context')
  assert.equal(parent.inputSHA256,sha(readFileSync(join(folder,'metadata.json'))),'Different bridge revision')
  assert.equal(parent.bridgeSHA256,meta.outputs['Galhyeon-A1-A2.blend'])
  assert(model.estimate===true&&model.applied===false&&model.approved===false&&
    model.navigable===false&&model.verifiedElevation===false,'Expected unapproved visual study')
  assert.equal(model.crs,'EPSG:5186')
  assert.deepEqual(model.origin,[198450,534750])
  assert.equal(model.datumM,55)
  assert(Math.abs(model.bridgeLengthM-meta.fit.spanM)<.001,'Different bridge length')
  assert.deepEqual(Object.keys(model.rows).sort(),['A1','A2'])
  const ends={}
  for(const key of ['A1','A2']){
    const pier=piers.find(p=>p.label===key)
    const rows=model.rows[key]
    assert.deepEqual(rows.map(r=>r.distanceM),[0,5,10,15,20,25],key+' section spacing')
    const start=rows[0]
    assert(pier&&close(start.centre,pier.centre)&&close(start.across,pier.across)&&
      close(start.along,pier.along)&&Math.abs(start.crownZ-pier.crownZ)<.0001,key+' abutment mismatch')
    const sections=rows.map((row,i)=>{
      const {centre,along,across,crownZ,leftM,rightM,distanceM}=row
      assert([centre,along,across].every(a=>a.length===2&&a.every(Number.isFinite)))
      assert(Number.isFinite(crownZ)&&Math.abs(Math.hypot(...along)-1)<.0001&&leftM>0&&rightM>0)
      if(i){
        const prev=rows[i-1].centre
        const delta=centre.map((v,j)=>v-prev[j])
        const signed=delta[0]*along[0]+delta[1]*along[1]
        assert(Math.abs(Math.hypot(...delta)-5)<.1&&signed*(key==='A1'?-1:1)>4.8,
          key+' section direction')
      }
      return {centre,along,across,crownZ,leftM,rightM,distanceM}
    })
    ends[key]={sections,parts:0,triangles:0,bankTriangles:0}
    grouped.set(key+'_approach',new Map())
    grouped.set(key+'_bank',new Map())
  }
  const palette=new Map()
  for(const [name,s]of Object.entries(model.materials)){
    assert(s.length===6&&s.every(v=>Number.isFinite(v)&&v>=0&&v<=1),'Bad finish '+name)
    palette.set(name,materials.length)
    materials.push({rgba:[s[0],s[1],s[2],s[5]],metal:s[3],rough:s[4],name})
  }
  const seen=new Set()
  let triangles=0,maxErrorM=0
  for(const {name,material,vertices,faces}of model.parts){
    const key=name.split('_')[0]
    const token=JSON.stringify([name,material])
    assert(Object.hasOwn(ends,key)&&!seen.has(token)&&palette.has(material),'Unexpected approach part '+token)
    seen.add(token)
    const bank=/^(A1|Bank)/.test(material)
    const group=grouped.get(key+(bank?'_bank':'_approach'))
    const category=bank?'Bank':'Approach'
    const mat=palette.get(material)
    const fine=/_(Tufts|Ribs|Joints)$/.test(name)||material==='BankMoss'
    const id=mat+'.'+Number(fine)
    if(!group.has(id))group.set(id,{category,mat,fine,items:[],size:0,count:0})
    assert(vertices.length>=3&&faces.length,name+' is empty')
    // ENU to the same right-handed Y-up frame as the GLB: east, up, -north.
    // Retain the original winding. The study uses flat-shaded triangles.
    const p=new Float32Array(vertices.length*3)
    const ix=new Uint32Array(faces.length*3)
    for(let j=0;j<vertices.length;j++){
      const v=vertices[j]
      assert(v.length===3&&v.every(Number.isFinite),name+' non-finite coordinate')
      const [x,y,z]=v
      const start=ends[key].sections[0]
      assert(Math.hypot(x-start.centre[0],y-start.centre[1],z-start.crownZ)<95,
        name+' outside local study frame')
      p.set([x,z,-y],j*3)
      maxErrorM=Math.max(maxErrorM,Math.abs(p[3*j]-x),Math.abs(p[3*j+1]-z),Math.abs(p[3*j+2]+y))
    }
    for(let j=0;j<faces.length;j++){
      const tri=faces[j]
      assert(tri.length===3&&tri.every(v=>Number.isInteger(v)&&v>=0&&v<vertices.length),name+' bad face')
      const [a,b,c]=tri.map(v=>v*3)
      const sx=p[b]-p[a],sy=p[b+1]-p[a+1],sz=p[b+2]-p[a+2]
      const tx=p[c]-p[a],ty=p[c+1]-p[a+1],tz=p[c+2]-p[a+2]
      assert(Math.hypot(sy*tz-sz*ty,sz*tx-sx*tz,sx*ty-sy*tx)>1e-11,name+' collapsed face')
      ix.set(tri,3*j)
    }
    const batch=group.get(id)
    batch.items.push({p,ix,matrix:new Matrix4()})
    batch.size+=vertices.length
    batch.count+=ix.length
    triangles+=faces.length
    ends[key].triangles+=faces.length
    ends[key].parts++
    if(bank)ends[key].bankTriangles+=faces.length
  }
  assert(maxErrorM<.00005,'Spatial precision lost')
  for(const end of Object.values(ends))assert(end.triangles>end.bankTriangles&&end.bankTriangles>0)
  return {ends,triangles,maxErrorM,parts:seen.size,sha:sha(raw),parentSHA256:model.parentSHA256,
    estimate:true,approved:false,applied:false,navigable:false,limitations:model.limitations}
}
