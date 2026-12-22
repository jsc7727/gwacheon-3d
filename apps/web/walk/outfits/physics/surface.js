import {DynamicDrawUsage,Matrix4,Vector3} from 'three'
import {easeCut} from './pattern.js'

// One displacement field per garment section, shared by the panels,
// piping, button bands and stitch vertices. Never integrate render vertices
// themselves: their density varies hugely with decorative detail.
export function bindFabric(mesh,panel){
  const {spec,n,end,coordinate}=panel
  const geo=mesh.geometry
  const {position:p,normal}=geo.attributes
  p.setUsage(DynamicDrawUsage)
  normal.setUsage(DynamicDrawUsage)
  const rest=p.array.slice(),sourceNormals=normal.array.slice()
  const ix=new Uint16Array(4*p.count),weights=new Float32Array(4*p.count)
  const axis=new Float32Array(p.count*4)
  const child=mesh.parent===end
  const local=child?end.position:new Vector3()
  const origin=new Matrix4(),point=new Vector3()
  const displacement=new Float32Array(panel.targets.length)
  const isTop=spec.kind==='top'
  // Preserve the original regional print, dye, UVs and tailored folds.
  for(let i=0;i<p.count;i++){
    const j=3*i,k=4*i
    const [x,y,z]=easeCut(spec,rest[j]+local.x,rest[j+1]+local.y,rest[j+2]+local.z)
    rest[j]=x-local.x;rest[j+1]=y-local.y;rest[j+2]=z-local.z
    const {key,next,mix,f,a,weight}=coordinate(x,y,z)
    ix.set([key*3,next*3,(key+n)*3,(next+n)*3],k)
    weights.set([weight*(1-mix)*(1-f),weight*mix*(1-f),weight*(1-mix)*f,weight*mix*f],k)
    // Short wrinkles resolve the compression between two coarser rows.
    // Phase is fixed in pattern space. Only measured compression drives
    // their amplitude; no wall clock or random frame noise is involved.
    const freq=isTop?98:121
    const phase=y*freq+2.7*Math.sin(a*3+.8)+1.25*Math.cos(a*5-y*9)
    axis[k]=Math.sin(a);axis[k+1]=-Math.cos(a)
    axis[k+2]=Math.sin(phase);axis[k+3]=Math.cos(phase)*freq
  }
  const out=p.array,normals=normal.array
  p.array.set(rest)
  p.needsUpdate=true
  function deform(rootWorld,field,compression){
    origin.copy(mesh.parent.matrixWorld).invert().multiply(rootWorld)
    const rot=origin.elements
    for(let i=0;i<field.length;i+=3){
      point.fromArray(field,i)
      displacement[i]=rot[0]*point.x+rot[4]*point.y+rot[8]*point.z
      displacement[i+1]=rot[1]*point.x+rot[5]*point.y+rot[9]*point.z
      displacement[i+2]=rot[2]*point.x+rot[6]*point.y+rot[10]*point.z
    }
    for(let i=0;i<p.count;i++){
      const j=3*i,k=4*i
      let dx=0,dy=0,dz=0,stress=0
      for(let t=k;t<k+4;t++){
        const w=weights[t],q=ix[t]
        dx+=w*displacement[q]
        dy+=w*displacement[q+1]
        dz+=w*displacement[q+2]
        stress+=w*compression[q/3]
      }
      const fold=stress*axis[k+2]
      out[j]=rest[j]+dx+axis[k]*fold
      out[j+1]=rest[j+1]+dy
      out[j+2]=rest[j+2]+dz+axis[k+1]*fold
      // Transform the authored normal by the inverse transpose of the
      // local shear, avoiding faceting across duplicated UV and colour seams.
      const nx=sourceNormals[j],nz=sourceNormals[j+2]
      const ny=sourceNormals[j+1]-(nx*axis[k]+nz*axis[k+1])*stress*axis[k+3]
      const inv=1/Math.sqrt(nx*nx+ny*ny+nz*nz||1)
      normals[j]=nx*inv;normals[j+1]=ny*inv;normals[j+2]=nz*inv
    }
    p.needsUpdate=normal.needsUpdate=true
  }
  function reset(){
    out.set(rest)
    normals.set(sourceNormals)
    p.needsUpdate=normal.needsUpdate=true
  }
  geo.computeBoundingSphere()
  geo.boundingSphere.radius+=.135
  return {deform,reset,mesh}
}
