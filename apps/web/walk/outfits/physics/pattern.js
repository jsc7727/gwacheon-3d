import {MathUtils,Matrix4,Vector3,Quaternion} from 'three'

// Collision surfaces follow the cut of each original garment. Each row is
// [axial y, lateral radius, depth radius, centre x, centre z, open angle,
// attachment]. A whole sleeve or leg crosses the elbow or knee continuously.
const tau=2*Math.PI
const ease=MathUtils.smoothstep
export function cut(style,kind,side){
  const s=side==='R'?1:-1
  const e=style==='E',f=style==='F'
  if(kind==='top'){
    const low=f?-.077:-.114
    const open=f?.44:e?.31:0
    const depth=f?.17:e?.168:.152
    const width=f?.218:e?.209:.20
    const rows=[
      [.427,.184,.108,0,0,open,1],[.397,.202,.124,0,-.002,open,1],
      [.337,.203,.134,0,-.004,open,.85],[.27,.194,.14,0,-.005,open,.65],
      [.20,.189,.14,0,-.003,open,.46],[.136,.19,.139,0,0,open,.33],
      [.082,.196,.146,0,0,open,.21],[.029,width-.006,depth-.01,0,.001,open,.12],
      [low*.25,width,depth,0,.004,open*1.12,.065],[low*.68,width+.007,depth+.005,0,.005,open*1.2,.02],
      [low,width+.01,depth+.009,0,.006,open*1.25,0]
    ]
    return {kind,rows,n:18,closed:!open,first:'Spine',tip:low,style}
  }
  if(kind==='pants'){
    const end=f?-.398:e?-.436:-.289
    // Allow extra circumference at the knee, with a single wider gusset
    // spanning either side of the hinge instead of a short central edge.
    const d=f?.102:e?.095:.092
    const width=f?.096:e?.09:.084
    const rows=[
      [-.043,.078,d,s*.001,.004,0,1],[-.116,.089,d+.004,s*.005,.004,0,.82],
      [-.19,width,d+.006,s*.009,.004,0,.58],[-.27,width,d,s*.01,-.003,0,.38],
      [-.350,width-.003,d-.003,s*.009,-.008,0,.29],
      [-.43,.091,d+.001,s*.005,-.005,0,.48],[-.511,width-.003,d,s*.007,.008,0,.34],[-.607,width,d,s*.011,.009,0,.19],
      [-.662,width+.001,d,s*.013,.006,0,.12]
    ]
    if(end<-.31)rows.push([-.733,width+.004,d+.006,s*.015,.003,0,.09])
    rows.push([-.43+end+.037,width+.006,d+.008,s*.016,.001,0,.04],
              [-.43+end,width+.007,d+.008,s*.016,0,0,.02])
    return {kind,rows,n:10,closed:true,first:'Thigh'+side,second:'Shin'+side,joint:.43,side:s,style}
  }
  const end=e?-.109:f?-.26:-.214
  const rows=[
    [.005,.067,.085,0,0,0,1],[-.056,.079,.09,s*.018,0,0,.92],
    [-.126,.079,.084,s*.03,.004,0,.62],[-.196,.082,.086,s*.039,.006,0,.39],
    [-.253,.082,.085,s*.046,.006,0,.38],[-.301,.079,.081,s*.048,.004,0,.56],
    [-.354,.078,.082,s*.05,-.003,0,.34]
  ]
  if(!e)rows.push([-.417,.079,.081,s*.05,-.005,0,.21],[-.475,.073,.076,s*.049,-.006,0,.2])
  if(f)rows.push([-.515,.061,.064,s*.048,-.009,0,.51])
  rows.push([-.301+end,e?.069:.051,e?.071:.056,s*.048,-.011,0,e?.36:.91])
  return {kind,rows,n:8,closed:true,first:'Upper'+side,second:'Lower'+side,joint:.301,side:s,style}
}

// Keep the side seams of wide trousers outside the leg axis. Give the
// jackets a little more width below the ribcage than the fitted underlayer.
export function easeCut(spec,x,y,z){
  if(spec.kind==='pants'){
    const w=ease(-y,.058,.38)
    const flare=ease(-y,.45,.77)
    const outside=ease(x*spec.side,-.045,.072)
    const gain=w*(.06+.095*flare)
    x+=spec.side*outside*gain*.11
    z*=1+gain*.72
  }else if(spec.kind==='top'){
    const amount=1-ease(y,.015,.32)
    x*=1+.056*amount
    z*=1+.046*amount
  }
  return [x,y,z]
}

export function panel(spec,root){
  const {n,rows,closed,kind}=spec
  const base=root.getObjectByName(spec.first),end=spec.second?root.getObjectByName(spec.second):null
  const indices=[],pin=[],xyz=[]
  const m=new Matrix4(),v=new Vector3(),bend=new Quaternion(),identity=new Quaternion()
  const stride=closed?n:n-1
  // Straddle the front and rear creases symmetrically. A particle centred
  // on the back of a deeply bent knee can be trapped between two limbs.
  const shift=kind==='pants'?.5:0
  for(let j=0;j<rows.length;j++){
    const [y,w,d,cx,cz,gap,p]=rows[j]
    for(let i=0;i<n;i++){
      const a=gap+(tau-2*gap)*(i+shift)/stride
      const edge=kind==='top'&&!closed&&(i===0||i===n-1)
      const tilt=kind==='top'&&spec.style==='F'?-.015*Math.sin(a)*(1-ease(y,-.07,.13)):0
      xyz.push(cx+w*Math.sin(a),y+tilt,cz-d*Math.cos(a))
      pin.push(edge&&p!==1?p*.94:p)
      if(!j||i>=stride)continue
      const a0=(j-1)*n+i,a1=(j-1)*n+(i+1)%n
      const b0=a0+n,b1=a1+n
      if((i+j)%2===0)indices.push(a0,b0,a1,a1,b0,b1)
      else indices.push(a0,b0,b1,b1,a1,a0)
    }
  }
  const targets=new Float32Array(xyz.length)
  const center=new Vector3()

  const length=new Float32Array(rows.length)
  const column=new Float32Array(rows.length*3)
  // Redistribute material along the path of a bent leg or elbow instead
  // of placing the whole extension in the single edge over the kneecap.
  function slide(){
    for(let i=0;i<n;i++){
      for(let j=0;j<rows.length;j++){
        const k=3*(i+j*n),q=3*j
        column[q]=targets[k];column[q+1]=targets[k+1];column[q+2]=targets[k+2]
        if(j)length[j]=length[j-1]+Math.hypot(column[q]-column[q-3],column[q+1]-column[q-2],column[q+2]-column[q-1])
      }
      let lower=0
      for(let j=1;j<rows.length-1;j++){
        const s=(rows[0][0]-rows[j][0])/(rows[0][0]-rows.at(-1)[0])*length.at(-1)
        while(lower<rows.length-2&&length[lower+1]<s)lower++
        const t=(s-length[lower])/Math.max(1e-6,length[lower+1]-length[lower])
        for(let d=0;d<3;d++){
          const a=3*lower+d
          targets[3*(i+j*n)+d]=column[a]+t*(column[a+3]-column[a])
        }
      }
    }
  }
  const weights=rows.map(([y])=>end?ease(-y,spec.joint-.073,spec.joint+.073):0)
  function update(inverse){
    m.multiplyMatrices(inverse,base.matrixWorld)
    center.set(0,0,0)
    for(let j=0;j<rows.length;j++){
      const t=weights[j]
      // Blend rotations about the hinge. Linearly mixing two posed radii
      // would shrink the back of the knee into the shin during a jump.
      if(t)bend.slerpQuaternions(identity,end.quaternion,t)
      for(let i=0;i<n;i++){
        const k=(j*n+i)*3
        v.fromArray(xyz,k)
        if(t)v.sub(end.position).applyQuaternion(bend).add(end.position)
        v.applyMatrix4(m).toArray(targets,k)
        if(j===rows.length-2)center.add(v)
      }
    }
    if(end)slide()
    center.divideScalar(n)
    return targets
  }
  function coordinate(x,y,z){
    let j=0
    while(j<rows.length-2&&y<rows[j+1][0])j++
    const r=rows[j],s=rows[j+1]
    const f=MathUtils.clamp((r[0]-y)/(r[0]-s[0]),0,1)
    const value=k=>r[k]+(s[k]-r[k])*f
    let a=Math.atan2((x-value(3))/value(1),-(z-value(4))/value(2))
    if(a<0)a+=tau
    const u=(MathUtils.clamp((a-value(5))/(tau-2*value(5)),0,1)*stride-shift+n)%n
    const i=Math.min(stride-1,Math.floor(u)),mix=u-i
    const key=j*n+i,next=j*n+(i+1)%n
    return {key,next,f,mix,a,weight:kind==='top'?1-ease(y,.285,.403):ease(-y,.01,.108)}
  }
  return {n,rows,spec,local:xyz,targets,center,base,end,update,coordinate,pins:Float32Array.from(pin),triangles:Uint16Array.from(indices)}
}
