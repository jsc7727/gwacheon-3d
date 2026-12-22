import * as T from 'three'
import {outfit as denim} from '../walk/outfits/denim.js'
import {outfit as cardigan} from '../walk/outfits/cardigan.js'
import {outfit as rugby} from '../walk/outfits/rugby.js'
import {outfit as hoodie} from './hoodie.js'
import {outfit as trench} from './trench.js'
import {outfit as office} from './office.js'
import {face} from '../walk/outfits/face.js'
import {citizenHair} from '../walk/outfits/hair.js'

export const joints=['Hips','Spine','Head','ThighL','ThighR','ShinL','ShinR','ShoeL','ShoeR','UpperL','UpperR','LowerL','LowerR']
const wardrobe=[denim,cardigan,rugby,hoodie,trench,office]
// Source colours are the actual per-panel dyes used by each garment. Retain
// existing folds, stitching and tonal differences when changing the dye.
const dyes=[
  [[0x8198bf,0x92a6c6,0x9eacc6,0x60799d],[0x49454a,0x544e50,0x383437],[0xd3c4af,0xad9a87]],
  [[0xffcf70,0xffdc88,0xeebe63,0xdc9c43],[0x91a8c7,0xa1b7d1,0x61778f],[0xccadd7,0xac87be,0xe0c6e4]],
  [[0x354c42,0x32473e],[0xc9af8d,0xac906e,0xe1c9a5,0x93785b],[0xf4e7ce,0xe3d4b9,0xfff3df]],
  [[0xa45642,0x874130,0x633328,0xae604b,0xbe7058],[0x344656,0x405466,0x263746],[0xc7c6ba]],
  [[0xd5b996,0xe3c9a8,0xb99b78,0xa68667],[0x283646,0x364757,0x1e2937],[0x854d37,0x9d6349,0x542f24]],
  [[0x263751,0x344967,0x192638,0x475a70],[0x686e78,0x515964,0x777e89],[0x874552,0x743742]]
].map(sets=>sets.map(set=>set.map(c=>new T.Color(c))))
const skin=new T.Color(0xf3bc94)
const luminance=(r,g,b)=>.213*r+.715*g+.072*b
const energy=c=>luminance(c.r,c.g,c.b)
const cap=new T.Color(0x31344e),hat=new T.Color(0x92704f)

// Normalised colour multipliers preserve the highlights already modelled
// into strands, wool and skin. Dark trim and eye details stay unpainted.
function classify(mesh,part,style){
  if(part==='hair'){
    if(mesh.name.startsWith('Cap'))return (r,g,b)=>r<.125?[3,energy(cap)]:null
    if(mesh.name.startsWith('Hat'))return ()=>[3,energy(hat)]
    return ()=>[4,.021]
  }
  if(part==='face')return mesh.name==='Face_Skin'?(r,g)=>r>.38&&g>.13?[5,0]:null:()=>null
  const all=dyes[style].map((set,i)=>[i+1,energy(set[0]),set])
  const gain=style===0&&mesh.material.map?1.19:1
  return (r,g,b)=>{
    r/=gain;g/=gain;b/=gain
    const close=c=>Math.abs(r-c.r)<c.r*.055+.0002&&Math.abs(g-c.g)<c.g*.055+.0002&&Math.abs(b-c.b)<c.b*.055+.0002
    if(close(skin))return [5,0]
    if(style===3){
      // The pullover has baked occlusion on its cuffs and hood. Test the
      // channel ratios so the same dye covers the shaded folds as well.
      for(const dye of all)for(const c of dye[2]){
        const ratio=r/c.r
        if(ratio>.34&&ratio<1.3&&Math.abs(g/c.g-ratio)<.001&&Math.abs(b/c.b-ratio)<.001)return dye
      }
    }
    for(const dye of all)if(dye[2].some(close))return dye
    return null
  }
}

// One indexed buffer per cut, face or hairstyle. All vertices are expressed
// in the local frame of their own pivot, so one draw can pose many people.
function pack(root,part,style){
  const entries=[]
  let vertices=0,indices=0
  root.traverseVisible(mesh=>{
    if(!mesh.isMesh)return
    const g=mesh.geometry
    if(!g.attributes.color||!g.attributes.normal)throw Error('Uncoloured citizen part '+mesh.name)
    let node=mesh,joint=2
    const local=new T.Matrix4()
    while(node&&node!==root){
      const bone=joints.indexOf(node.name)
      if(bone>=0){joint=bone;break}
      node.updateMatrix()
      local.premultiply(node.matrix)
      node=node.parent
    }
    entries.push({mesh,g,joint,local})
    vertices+=g.attributes.position.count
    indices+=g.index?.count??g.attributes.position.count
  })
  if(!entries.length)throw Error('Missing '+part+' '+style)
  const xyz=new Float32Array(3*vertices),norm=new Float32Array(3*vertices)
  const rgb=new Float32Array(3*vertices),tags=new Uint8Array(vertices*2)
  const tri=vertices>65535?new Uint32Array(indices):new Uint16Array(indices)
  let base=0,at=0
  const v=new T.Vector3()
  for(const {mesh,g,joint,local} of entries){
    const {position,normal,color}=g.attributes
    const basis=new T.Matrix3().getNormalMatrix(local)
    const tint=classify(mesh,part,style)
    for(let i=0;i<position.count;i++){
      const ix=base+i
      v.fromBufferAttribute(position,i).applyMatrix4(local).toArray(xyz,3*ix)
      v.fromBufferAttribute(normal,i).applyMatrix3(basis).normalize().toArray(norm,3*ix)
      const r=color.getX(i),b=color.getZ(i),green=color.getY(i)
      const role=tint(r,green,b)
      tags[ix*2]=joint
      tags[ix*2+1]=role?.[0]??0
      if(role?.[0]===5){
        rgb.set([r/skin.r,green/skin.g,b/skin.b],3*ix)
      }else if(role){
        const factor=Math.min(part==='hair'?3.9:1.55,Math.max(.15,luminance(r,green,b)/role[1]))
        rgb.fill(factor,3*ix,3*ix+3)
      }else rgb.set([r,green,b],3*ix)
    }
    for(let i=0;i<(g.index?.count??position.count);i++)tri[at++]=base+(g.index?g.index.getX(i):i)
    base+=position.count
  }
  const result=new T.BufferGeometry()
  result.setAttribute('position',new T.BufferAttribute(xyz,3))
  result.setAttribute('normal',new T.BufferAttribute(norm,3))
  result.setAttribute('color',new T.BufferAttribute(rgb,3))
  result.setAttribute('pivotDye',new T.BufferAttribute(tags,2))
  result.setIndex(new T.BufferAttribute(tri,1))
  return result
}

export function citizenGeometry(rig,part,style){
  if(part==='hair')return pack(citizenHair(style),part,style)
  const body=rig.clone(true)
  if(part==='face')face(body,style)
  else wardrobe[style](body)
  return pack(body,part,style)
}
