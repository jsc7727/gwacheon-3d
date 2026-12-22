// Metres, kilograms, seconds. A target is the animated rest position, not a
// replacement pattern. Velocity belongs to the displacement from that target.
const {min,max,sqrt,atan2,PI,floor}=Math
const clamp=x=>min(1,max(0,x))
const eps=1e-14

// Mass by incident triangle area. Use all unique edges for tensile stretch,
// the angle opposite each longest edge for in-plane shear, and a signed
// dihedral across each interior seam for bending.
function pattern(rest,index,pins,density,spacing){
  const n=pins.length,mass=new Float64Array(n)
  const adjacent=Array.from({length:n},(_,i)=>new Set([i*3]))
  const edges=[],shears=[],bends=[],pairs=new Map()
  const distance2=(a,b)=>(rest[a]-rest[b])**2+(rest[a+1]-rest[b+1])**2+(rest[a+2]-rest[b+2])**2
  function edge(i,j,k){
    const key=min(i,j)*rest.length+max(i,j)
    const opposite=pairs.get(key)
    if(opposite===undefined){
      pairs.set(key,k)
      edges.push(i,j,sqrt(distance2(i,j)),0)
      adjacent[i/3].add(j)
      adjacent[j/3].add(i)
    }else if(k!==opposite){
      const theta=hinge(rest,i,j,k,opposite)
      bends.push(i,j,k,opposite,theta,0)
    }
  }
  for(let f=0;f<index.length;f+=3){
    let i=index[f]*3,j=index[f+1]*3,k=index[f+2]*3
    if(max(i,j,k)>=rest.length)throw RangeError('Cloth triangle outside particle array')
    const a=distance2(i,j),b=distance2(j,k),c=distance2(k,i)
    const area=.25*sqrt(max(0,4*a*b-(a+b-c)**2))
    if(!(area>1e-11))continue
    const share=area*density/3
    mass[i/3]+=share;mass[j/3]+=share;mass[k/3]+=share
    edge(i,j,k);edge(j,k,i);edge(k,i,j)
    if(b>a&&b>=c)[i,j,k]=[j,k,i]
    else if(c>a&&c>b)[i,j,k]=[k,i,j]
    const ij=distance2(i,j),sum=distance2(i,k)+distance2(j,k)
    shears.push(i,j,k,.5*(sum-ij),.5*sum,0)
  }
  for(let i=0;i<n;i++)mass[i]=pins[i]===1?0:1/(mass[i]||density*spacing*spacing)
  return {mass,adjacent,edges:new Float64Array(edges),shears:new Float64Array(shears),bends:new Float64Array(bends)}
}

// Long-range attachments limit strain concentration next to a fixed seam on
// long pieces. Use shortest distances *along* the pattern, never a chord
// through a cylindrical sleeve. Shortening, folding and draping are free.
function anchors(rest,w,links){
  const distance=new Float64Array(w.length).fill(Infinity)
  const origin=new Int32Array(w.length).fill(-1),queue=[]
  for(let i=0;i<w.length;i++)if(w[i]===0){
    origin[i]=i*3
    distance[i]=0
    queue.push(i)
  }
  for(let at=0;at<queue.length;at++){
    const i=queue[at],a=i*3
    for(const b of links[i]){
      const j=b/3
      if(distance[j]<=distance[i])continue
      const candidate=distance[i]+sqrt((rest[a]-rest[b])**2+(rest[a+1]-rest[b+1])**2+(rest[a+2]-rest[b+2])**2)
      if(candidate>=distance[j])continue
      distance[j]=candidate
      origin[j]=origin[i]
      queue.push(j)
    }
  }
  return (x,allowance)=>{
    for(let p=0;p<w.length;p++){
      const i=3*p,j=origin[p]
      if(j<0||i===j)continue
      const maximum=distance[p]*allowance
      const a=x[i]-x[j],b=x[i+1]-x[j+1],c=x[i+2]-x[j+2]
      const d2=a*a+b*b+c*c
      if(d2<=maximum*maximum)continue
      const scale=maximum/sqrt(d2)
      x[i]=x[j]+a*scale
      x[i+1]=x[j+1]+b*scale
      x[i+2]=x[j+2]+c*scale
    }
  }
}

function stretch(x,w,edges,alpha,reverse){
  for(let t=0;t<edges.length;t+=4){
    const e=reverse?edges.length-4-t:t
    const i=edges[e],j=edges[e+1],a=w[i/3],b=w[j/3]
    const u=x[i]-x[j],v=x[i+1]-x[j+1],z=x[i+2]-x[j+2]
    const d=sqrt(u*u+v*v+z*z)
    if(d<1e-8||a+b===0)continue
    const lambda=(edges[e+2]-d-alpha*edges[e+3])/(a+b+alpha)
    edges[e+3]+=lambda
    const p=a*lambda/d,q=b*lambda/d
    x[i]+=p*u;x[i+1]+=p*v;x[i+2]+=p*z
    x[j]-=q*u;x[j+1]-=q*v;x[j+2]-=q*z
  }
}

function shear(x,w,faces,alpha){
  for(let t=0;t<faces.length;t+=6){
    const i=faces[t],j=faces[t+1],k=faces[t+2],a=w[i/3],b=w[j/3],c=w[k/3]
    const ux=x[i]-x[k],uy=x[i+1]-x[k+1],uz=x[i+2]-x[k+2]
    const vx=x[j]-x[k],vy=x[j+1]-x[k+1],vz=x[j+2]-x[k+2]
    const u2=ux*ux+uy*uy+uz*uz,v2=vx*vx+vy*vy+vz*vz,uv=ux*vx+uy*vy+uz*vz
    // C = (dot(u,v)-restDot)/restLength; multiply through by restLength².
    const soft=alpha*faces[t+4],denom=a*v2+b*u2+c*(u2+v2+2*uv)+soft
    if(denom<=eps)continue
    const d=(faces[t+3]-uv-soft*faces[t+5])/denom
    faces[t+5]+=d
    x[i]+=d*a*vx;x[i+1]+=d*a*vy;x[i+2]+=d*a*vz
    x[j]+=d*b*ux;x[j+1]+=d*b*uy;x[j+2]+=d*b*uz
    x[k]-=d*c*(ux+vx);x[k+1]-=d*c*(uy+vy);x[k+2]-=d*c*(uz+vz)
  }
}

// atan2 keeps the restoring torque nonzero even next to a flat rest pose.
// With no weights, evaluate the rest angle once during pattern construction.
function hinge(x,i,j,k,l,w,hinges,t,alpha){
  const ex=x[j]-x[i],ey=x[j+1]-x[i+1],ez=x[j+2]-x[i+2]
  const ax=x[k]-x[i],ay=x[k+1]-x[i+1],az=x[k+2]-x[i+2]
  const bx=x[l]-x[i],by=x[l+1]-x[i+1],bz=x[l+2]-x[i+2]
  const ux=ey*az-ez*ay,uy=ez*ax-ex*az,uz=ex*ay-ey*ax
  const vx=ey*bz-ez*by,vy=ez*bx-ex*bz,vz=ex*by-ey*bx
  const e2=ex*ex+ey*ey+ez*ez,u2=ux*ux+uy*uy+uz*uz,v2=vx*vx+vy*vy+vz*vz
  if(min(e2,u2,v2)<eps)return 0
  const len=sqrt(e2),theta=atan2(len*(ux*bx+uy*by+uz*bz),ux*vx+uy*vy+uz*vz)
  if(!w)return theta
  let c=theta-hinges[t+4]
  if(c>PI)c-=2*PI
  if(c< -PI)c+=2*PI
  const p=(ax*ex+ay*ey+az*ez)/e2,q=(bx*ex+by*ey+bz*ez)/e2
  const kx=-len*ux/u2,ky=-len*uy/u2,kz=-len*uz/u2
  const lx=len*vx/v2,ly=len*vy/v2,lz=len*vz/v2
  const jx=-p*kx-q*lx,jy=-p*ky-q*ly,jz=-p*kz-q*lz
  const ix=-kx-lx-jx,iy=-ky-ly-jy,iz=-kz-lz-jz
  const wi=w[i/3],wj=w[j/3],wk=w[k/3],wl=w[l/3]
  const denom=wi*(ix*ix+iy*iy+iz*iz)+wj*(jx*jx+jy*jy+jz*jz)+wk*e2/u2+wl*e2/v2+alpha
  if(denom<=eps)return
  const delta=(-c-alpha*hinges[t+5])/denom
  hinges[t+5]+=delta
  x[i]+=delta*wi*ix;x[i+1]+=delta*wi*iy;x[i+2]+=delta*wi*iz
  x[j]+=delta*wj*jx;x[j+1]+=delta*wj*jy;x[j+2]+=delta*wj*jz
  x[k]+=delta*wk*kx;x[k+1]+=delta*wk*ky;x[k+2]+=delta*wk*kz
  x[l]+=delta*wl*lx;x[l+1]+=delta*wl*ly;x[l+2]+=delta*wl*lz
}

// When deep contact forces the cloth away from a tight tether, share that
// displacement along stretched edges before the hard contact pass.
function distribute(x,w,edges,reverse){
  let changed=false
  for(let q=0;q<edges.length;q+=4){
    const t=reverse?edges.length-q-4:q
    const i=edges[t],j=edges[t+1],a=w[i/3],b=w[j/3]
    if(!a&&!b)continue
    const u=x[i]-x[j],v=x[i+1]-x[j+1],z=x[i+2]-x[j+2]
    const d2=u*u+v*v+z*z,rest=edges[t+2],r=d2>rest*rest?rest*1.055:rest*.78
    if(d2<eps||(d2>rest*rest?d2<=r*r:d2>=r*r))continue
    if(Math.abs(d2-r*r)<rest*rest*.006)continue
    changed=true
    const scale=(r/sqrt(d2)-1)/(a+b)
    x[i]+=a*scale*u;x[i+1]+=a*scale*v;x[i+2]+=a*scale*z
    x[j]-=b*scale*u;x[j+1]-=b*scale*v;x[j+2]-=b*scale*z
  }
  return changed
}

function body(x,start,w,capsules,thickness,friction,stats,measure=false){
  let largest=0
  for(const {a,b,radius,part} of capsules){
    const u=b.x-a.x,v=b.y-a.y,z=b.z-a.z
    const inverse=1/max(eps,u*u+v*v+z*z),r=radius+thickness
    const x0=min(a.x,b.x)-r,x1=max(a.x,b.x)+r
    const y0=min(a.y,b.y)-r,y1=max(a.y,b.y)+r
    const z0=min(a.z,b.z)-r,z1=max(a.z,b.z)+r
    for(let i=0;i<x.length;i+=3){
      if(!w[i/3]||x[i]<x0||x[i]>x1||x[i+1]<y0||x[i+1]>y1||x[i+2]<z0||x[i+2]>z1)continue
      const t=clamp(((x[i]-a.x)*u+(x[i+1]-a.y)*v+(x[i+2]-a.z)*z)*inverse)
      let nx=x[i]-a.x-u*t,ny=x[i+1]-a.y-v*t,nz=x[i+2]-a.z-z*t
      const d2=nx*nx+ny*ny+nz*nz
      if(d2>=r*r)continue
      const d=sqrt(d2),push=r-d
      largest=max(largest,push)
      if(measure)continue
      if(push>stats.maxCorrection){
        stats.maxCorrection=push
        stats.contactPart=part
      }
      if(d>1e-9){nx/=d;ny/=d;nz/=d}
      else{
        // Exactly on the axis: choose a perpendicular, including ball caps.
        const s=sqrt(u*u+v*v)
        nx=s>1e-10?v/s:1;ny=s>1e-10?-u/s:0;nz=0
      }
      const dx=x[i]-start[i],dy=x[i+1]-start[i+1],dz=x[i+2]-start[i+2]
      const dot=nx*dx+ny*dy+nz*dz
      const tx=dx-nx*dot,ty=dy-ny*dot,tz=dz-nz*dot
      const drag=min(1,friction*push/sqrt(tx*tx+ty*ty+tz*tz+eps))
      x[i]+=nx*push-tx*drag;x[i+1]+=ny*push-ty*drag;x[i+2]+=nz*push-tz*drag
      stats.bodyContacts++
    }
  }
  return largest
}

// Exactly opposed normals can trap alternating projection between limbs.
// Only for points still trapped, find an open direction on expanding shells,
// then refine the closest escape. No corresponding search on ordinary hits.
function clearance(x,y,z,capsules,thickness){
  let depth=0
  for(const {a,b,radius} of capsules){
    const u=b.x-a.x,v=b.y-a.y,w=b.z-a.z
    const dx=x-a.x,dy=y-a.y,dz=z-a.z
    const t=clamp((dx*u+dy*v+dz*w)/max(eps,u*u+v*v+w*w))
    const d2=(dx-u*t)**2+(dy-v*t)**2+(dz-w*t)**2,r=radius+thickness
    if(d2<r*r)depth=max(depth,r-sqrt(d2))
  }
  return depth
}
function separate(x,start,w,capsules,thickness){
  for(let i=0;i<x.length;i+=3){
    if(!w[i/3])continue
    let a=x[i],b=x[i+1],c=x[i+2]
    let depth=clearance(a,b,c,capsules,thickness)
    if(depth<1e-7)continue
    // Start nearer the unforced position when opposite normals have
    // bounced us deeper into the union than the previous sample.
    const prior=clearance(start[i],start[i+1],start[i+2],capsules,thickness)
    if(prior<depth){
      a=start[i];b=start[i+1];c=start[i+2];depth=prior
      if(prior===0){
        x[i]=a;x[i+1]=b;x[i+2]=c
        continue
      }
    }
    let best=Infinity
    for(let u=-1;u<=1;u++)for(let v=-1;v<=1;v++)for(let z=-1;z<=1;z++){
      if(!u&&!v&&!z)continue
      const length=sqrt(u*u+v*v+z*z)
      let lo=0,hi=depth/length
      while(lo<hi){
        if(!clearance(a+u*hi,b+v*hi,c+z*hi,capsules,thickness)){
          for(let s=0;s<12;s++){
            const mid=.5*(lo+hi)
            if(clearance(a+u*mid,b+v*mid,c+z*mid,capsules,thickness))lo=mid
            else hi=mid
          }
          best=hi*length
          x[i]=a+u*hi;x[i+1]=b+v*hi;x[i+2]=c+z*hi
          break
        }
        lo=hi
        hi=min(2*hi,best/length)
      }
    }
  }
}

// Local vertex/triangle contacts. Bucket points on the widest axis and
// reject in all three axes before doing barycentric work. This avoids
// rebuilding an all-pairs contact matrix at every pose.
function selfCollision(x,index,w,adjacent,spacing,gap){
  const heads=new Int32Array(2*w.length+1),next=new Int32Array(w.length)
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity]
  for(let i=0;i<x.length;i++){
    const k=i%3
    lo[k]=min(lo[k],x[i]);hi[k]=max(hi[k],x[i])
  }
  const span=hi.map((v,i)=>v-lo[i]),axis=span.indexOf(max(...span))
  const size=max(spacing,gap*3)
  return function collide(start,stats){
    heads.fill(-1)
    for(let i=0;i<x.length;i+=3){
      const cell=(floor(x[i+axis]/size)%heads.length+heads.length)%heads.length
      next[i/3]=heads[cell]
      heads[cell]=i
    }
    // Include a swept shell to recover a thin sheet crossed in one substep.
    const pad=gap+spacing*.65
    for(let f=0;f<index.length;f+=3){
      const i=index[f]*3,j=index[f+1]*3,k=index[f+2]*3
      const ax=x[i],ay=x[i+1],az=x[i+2]
      const ux=x[j]-ax,uy=x[j+1]-ay,uz=x[j+2]-az
      const vx=x[k]-ax,vy=x[k+1]-ay,vz=x[k+2]-az
      const nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx
      const n2=nx*nx+ny*ny+nz*nz
      if(n2<eps)continue
      const x0=min(ax,x[j],x[k])-pad,x1=max(ax,x[j],x[k])+pad
      const y0=min(ay,x[j+1],x[k+1])-pad,y1=max(ay,x[j+1],x[k+1])+pad
      const z0=min(az,x[j+2],x[k+2])-pad,z1=max(az,x[j+2],x[k+2])+pad
      const begin=floor((axis===0?x0:axis===1?y0:z0)/size)
      const end=floor((axis===0?x1:axis===1?y1:z1)/size)
      const u2=ux*ux+uy*uy+uz*uz,v2=vx*vx+vy*vy+vz*vz,uv=ux*vx+uy*vy+uz*vz
      const invN=1/sqrt(n2)
      const bins=min(end-begin+1,heads.length)
      for(let offset=0;offset<bins;offset++){
        const bucket=((begin+offset)%heads.length+heads.length)%heads.length
        for(let p=heads[bucket];p>=0;p=next[p/3]){
          if(x[p]<x0||x[p]>x1||x[p+1]<y0||x[p+1]>y1||x[p+2]<z0||x[p+2]>z1||
             p===i||p===j||p===k)continue
          const links=adjacent[p/3]
          if(links.has(i)||links.has(j)||links.has(k))continue
          const dx=x[p]-ax,dy=x[p+1]-ay,dz=x[p+2]-az
          const du=dx*ux+dy*uy+dz*uz,dv=dx*vx+dy*vy+dz*vz
          const b=(du*v2-dv*uv)/n2,c=(dv*u2-du*uv)/n2,a=1-b-c
          if(a< -1e-6||b< -1e-6||c< -1e-6)continue
          const distance=(nx*dx+ny*dy+nz*dz)*invN
          const prior=nx*(start[p]-a*start[i]-b*start[j]-c*start[k])+
            ny*(start[p+1]-a*start[i+1]-b*start[j+1]-c*start[k+1])+
            nz*(start[p+2]-a*start[i+2]-b*start[j+2]-c*start[k+2])
          const sign=prior<0?-1:1
          const correction=gap-distance*sign
          if(correction<=0)continue
          const wp=w[p/3],wi=a*w[i/3],wj=b*w[j/3],wk=c*w[k/3]
          const denom=wp+a*wi+b*wj+c*wk
          if(!denom)continue
          const force=correction*sign*invN/denom
          for(let axis=0;axis<3;axis++){
            const change=force*(axis===0?nx:axis===1?ny:nz)
            x[p+axis]+=wp*change
            x[i+axis]-=wi*change
            x[j+axis]-=wj*change
            x[k+axis]-=wk*change
          }
          stats.selfContacts++
        }
      }
    }
  }
}

export function clothSolver({positions,triangles,pins,material={},spacing=.05}){
  const {density=.3,friction=.52,bend=.014,stretch:compliance=.00016,damping=5,
    thickness=.0025,tether=.03}=material
  if(!positions.length||positions.length!==3*pins.length||triangles.length%3||
      !positions.every(Number.isFinite)||!pins.every(p=>p>=0&&p<=1)||
      ![spacing,density,friction,bend,compliance,damping,thickness,tether].every(Number.isFinite)||
      spacing<=0||density<=0||min(bend,compliance,damping,thickness,tether,friction)<0||friction>1)
    throw RangeError('Invalid cloth pattern or material')
  const n=pins.length,output=Float32Array.from(positions)
  const x=Float64Array.from(output),previous=Float64Array.from(output)
  const velocity=new Float64Array(x.length),start=new Float64Array(x.length),attachment=new Float64Array(x.length)
  const {mass:w,edges,bends,shears,adjacent}=pattern(x,triangles,pins,density,spacing)
  const support=anchors(x,w,adjacent)
  const collide=selfCollision(x,triangles,w,adjacent,spacing,min(2*thickness,.35*spacing))
  const stats={particles:n,edges:edges.length/4,bends:bends.length/6,shears:shears.length/6,steps:0}
  function clear(){
    stats.maxSpeed=stats.maxOffset=stats.maxStrain=stats.maxPinError=stats.maxPenetration=0
    stats.maxCorrection=stats.maxTetherExcess=stats.maxElongation=stats.maxCompression=0
    stats.strainA=stats.strainB=-1
    stats.targetStrain=0
    stats.contactPart=null
    stats.bodyContacts=stats.selfContacts=0
  }
  clear()
  function reset(targets=positions){
    if(targets.length!==x.length||!targets.every(Number.isFinite))throw RangeError('Invalid cloth reset')
    x.set(targets)
    previous.set(targets)
    output.set(targets)
    velocity.fill(0)
    stats.steps=0
    clear()
    return output
  }
  function step(dt,targets,capsules=[],acceleration={x:0,y:-9.81,z:0}){
    if(dt===0)return output
    const {x:ax,y:ay,z:az}=acceleration
    if(!(dt>0&&dt<=.1)||!Number.isFinite(ax+ay+az)||targets.length!==x.length)
      throw RangeError('Invalid cloth step')
    for(const {a,b,radius} of capsules){
      if(!(radius>=0)||!Number.isFinite(a.x+a.y+a.z+b.x+b.y+b.z+radius))throw RangeError('Invalid cloth collider')
    }
    const decay=Math.exp(-damping*dt),limit=min(3,.58*spacing/dt)
    const invDt2=1/(dt*dt)
    const alpha=compliance*invDt2
    // Convert angular error to arc length using a fibre-scale lever arm.
    const bendAlpha=bend*invDt2/max(1e-8,thickness*thickness)
    clear()
    for(let i=0;i<x.length;i+=3){
      if(!Number.isFinite(targets[i]+targets[i+1]+targets[i+2]))throw RangeError('Invalid cloth target')
      const u=velocity[i]*decay+ax*dt,v=velocity[i+1]*decay+ay*dt,z=velocity[i+2]*decay+az*dt
      const delta=dt*min(1,limit/sqrt(u*u+v*v+z*z+eps))
      for(let k=i;k<i+3;k++){
        start[k]=targets[k]+output[k]-previous[k]
        x[k]=w[i/3]?start[k]+delta*(k===i?u:k===i+1?v:z):targets[k]
      }
    }
    for(let i=3;i<edges.length;i+=4)edges[i]=0
    for(let i=5;i<bends.length;i+=6)bends[i]=0
    for(let i=5;i<shears.length;i+=6)shears[i]=0
    attachment.fill(0)
    for(let pass=0;pass<4;pass++){
      // Two sweeps from the hem, then two back towards it. Alternating
      // after every sweep tends to leave most strain on the fixed boundary.
      stretch(x,w,edges,alpha,pass<2)
      if(pass===0||pass===2){
        shear(x,w,shears,alpha*4)
        for(let t=0;t<bends.length;t+=6){
          hinge(x,bends[t],bends[t+1],bends[t+2],bends[t+3],w,bends,t,bendAlpha)
        }
      }
      // Fractional pins are compliant vector constraints. At 60 Hz a
      // weight p corrects p of the free prediction, independent of mass.
      for(let j=0;j<n;j++){
        const pin=pins[j]
        if(pin<=0||pin===1)continue
        const soft=(1-pin)/pin*invDt2/3600
        for(let k=3*j;k<3*j+3;k++){
          const change=(targets[k]-x[k]-soft*attachment[k])/(1+soft)
          attachment[k]+=change
          x[k]+=change
        }
      }
      support(x,1.055)
      if(pass===3&&thickness>0)collide(start,stats)
      for(let i=0;i<x.length;i+=3){
        const dx=x[i]-targets[i],dy=x[i+1]-targets[i+1],dz=x[i+2]-targets[i+2]
        const d2=dx*dx+dy*dy+dz*dz
        if(d2<=tether*tether)continue
        const ratio=tether/sqrt(d2)
        x[i]=targets[i]+dx*ratio
        x[i+1]=targets[i+1]+dy*ratio
        x[i+2]=targets[i+2]+dz*ratio
      }
      // Keep contacts ahead of the animated tether. Projecting on every
      // sweep also transfers a large correction to the surrounding fabric.
      if(capsules.length)body(x,start,w,capsules,thickness,friction,stats)
    }
    if(capsules.length){
      const skin=thickness+2e-7
      // A flexed knee can stretch the outside of a fold even when there
      // is no contact. Redistribute that strain before final projection.
      for(let it=0;it<18;it++){
        if(!distribute(x,w,edges,it%2))break
        body(x,start,w,capsules,skin,0,stats)
      }
      for(let it=0;it<5;it++){
        if(body(x,start,w,capsules,skin,0,stats)<1e-7)break
        if(it===4)separate(x,start,w,capsules,skin)
      }
      stats.maxPenetration=body(x,start,w,capsules,thickness,0,stats,true)
    }
    for(let i=0;i<x.length;i+=3){
      const dx=x[i]-start[i],dy=x[i+1]-start[i+1],dz=x[i+2]-start[i+2]
      const amount=sqrt(dx*dx+dy*dy+dz*dz)
      const a=x[i]-targets[i],b=x[i+1]-targets[i+1],c=x[i+2]-targets[i+2]
      const offset=sqrt(a*a+b*b+c*c)
      const excess=max(0,offset-tether)
      const factor=min(1/dt,limit/max(1e-12,amount))/(1+10*excess/spacing)
      velocity[i]=dx*factor
      velocity[i+1]=dy*factor
      velocity[i+2]=dz*factor
      stats.maxSpeed=max(stats.maxSpeed,amount*factor)
      stats.maxOffset=max(stats.maxOffset,offset)
      stats.maxTetherExcess=max(stats.maxTetherExcess,excess)
      if(!w[i/3])stats.maxPinError=max(stats.maxPinError,offset)
    }
    for(let t=0;t<edges.length;t+=4){
      const i=edges[t],j=edges[t+1]
      const d=sqrt((x[i]-x[j])**2+(x[i+1]-x[j+1])**2+(x[i+2]-x[j+2])**2)
      const strain=d/edges[t+2]-1
      if(Math.abs(strain)>max(stats.maxElongation,stats.maxCompression)){
        stats.strainA=i/3
        stats.strainB=j/3
        const length=sqrt((targets[i]-targets[j])**2+(targets[i+1]-targets[j+1])**2+(targets[i+2]-targets[j+2])**2)
        stats.targetStrain=length/edges[t+2]-1
      }
      stats.maxElongation=max(stats.maxElongation,strain)
      stats.maxCompression=max(stats.maxCompression,-strain)
    }
    stats.maxStrain=max(stats.maxElongation,stats.maxCompression)
    previous.set(targets)
    output.set(x)
    stats.steps++
    return output
  }
  return {positions:output,step,reset,stats}
}
