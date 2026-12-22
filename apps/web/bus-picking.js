import * as T from 'three'
import {FullScreenQuad} from 'three/addons/postprocessing/Pass.js'

// Only a click that actually intersects a bus reads one pixel on the GPU.
// The depth target belongs to the last opaque city pass. Never sample this
// texture from a street camera, while it is stale or bound for rendering.
export function depthTest(renderer,depth){
  const point=new T.Vector3(),pixel=new Uint8Array(4)
  const target=new T.WebGLRenderTarget(1,1,{depthBuffer:false})
  const quad=new FullScreenQuad(new T.ShaderMaterial({
    uniforms:{cityZ:{value:depth},hit:{value:point}},
    vertexShader:'void main(){gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader:`
      uniform sampler2D cityZ;
      uniform vec3 hit;
      void main(){
        float visible=step(hit.z-.000002,texture2D(cityZ,hit.xy).r);
        gl_FragColor=vec4(visible,0.,0.,1.);
      }`,depthTest:false,depthWrite:false
  }))
  return ndc=>{
    point.copy(ndc).multiplyScalar(.5).addScalar(.5)
    const previous=renderer.getRenderTarget()
    try{
      renderer.setRenderTarget(target)
      quad.render(renderer)
      renderer.readRenderTargetPixels(target,0,0,1,1,pixel)
      return pixel[0]===255
    }finally{renderer.setRenderTarget(previous)}
  }
}

export function busPicker(renderer,depth){
  const ray=new T.Raycaster()
  const matrix=new T.Matrix4()
  const a=new T.Vector3(),b=new T.Vector3()
  let visible
  return function pick(mesh,ids,camera,x,y,canvas,verify=true){
    if(!mesh.visible||!mesh.count||!ids.length||!canvas)return null
    const {left,top,width,height}=canvas.getBoundingClientRect()
    const u=x-left,v=y-top
    if(!(width>0&&height>0&&u>=0&&v>=0&&u<width&&v<height))return null
    // This is an intentional local pick. General scene picking must still
    // ignore traffic. Recompute because slots are compacted on every frame.
    mesh.computeBoundingSphere()
    const fade=mesh.geometry.getAttribute('visibility')
    function cast(px,py){
      ray.setFromCamera({x:px*2/width-1,y:1-py*2/height},camera)
      const hits=[]
      T.InstancedMesh.prototype.raycast.call(mesh,ray,hits)
      hits.sort((aa,bb)=>aa.distance-bb.distance)
      for(const hit of hits){
        if(fade.getX(hit.instanceId)<.06)continue
        const ndc=hit.point.project(camera)
        if(Math.max(Math.abs(ndc.x),Math.abs(ndc.y),Math.abs(ndc.z))>1)continue
        if(verify&&camera.isOrthographicCamera&&renderer.readRenderTargetPixels){
          visible??=depthTest(renderer,depth)
          if(!visible(ndc))return null
        }
        return ids[hit.instanceId]
      }
      return undefined
    }
    const direct=cast(u,v)
    if(direct!==undefined||!camera.isOrthographicCamera)return direct??null
    // At district scale 2.4 m of width may be less than two pixels.
    // Snap only to the nearest projected centreline and recheck the real
    // mesh there. Disable the fallback for close inspection.
    const metres=(camera.right-camera.left)/(camera.zoom*width)
    if(metres<.22)return null
    let limit=Math.min(9,4+1.3/metres),nearest
    for(let i=0;i<mesh.count;i++){
      if(fade.getX(i)<.06)continue
      mesh.getMatrixAt(i,matrix)
      matrix.premultiply(mesh.matrixWorld)
      a.set(0,1.6,-4.9).applyMatrix4(matrix).project(camera)
      b.set(0,1.6,4.9).applyMatrix4(matrix).project(camera)
      const sx=(a.x+1)*width/2,sy=(1-a.y)*height/2
      const dx=(b.x-a.x)*width/2,dy=(a.y-b.y)*height/2
      const t=T.MathUtils.clamp(((u-sx)*dx+(v-sy)*dy)/Math.max(dx*dx+dy*dy,1e-8),0,1)
      const px=sx+dx*t,py=sy+dy*t
      const distance=Math.hypot(u-px,v-py)
      if(distance<limit){
        limit=distance
        nearest=[px,py]
      }
    }
    return nearest?cast(...nearest)??null:null
  }
}
