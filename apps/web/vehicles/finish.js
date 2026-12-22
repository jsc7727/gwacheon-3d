// One material shared by every nearby passenger car. Rotating a wheel in
// the vertex shader keeps a stopped vehicle truly stationary and conserves
// the instancing budget. The local probe is the walking camera's own cube.
export function carFinish(material,probe){
  const before=material.onBeforeCompile
  material.customProgramCacheKey=()=> 'street-car-paint-1'
  material.onBeforeCompile=function(shader,renderer){
    before.call(this,shader,renderer)
    shader.uniforms.carProbe=probe
    shader.uniforms.carStreet={get value(){return probe.value?1:0}}
    shader.vertexShader=`
      attribute float wheel;
      attribute float enamel;
      attribute vec2 roll;
      varying float vehiclePart;
    `+shader.vertexShader.replace('#include <beginnormal_vertex>',`
      #include <beginnormal_vertex>
      float a=wheel*roll.x;
      mat2 rolling=mat2(cos(a),sin(a),-sin(a),cos(a));
      objectNormal.yz=rolling*objectNormal.yz;
    `).replace('#include <begin_vertex>',`
      #include <begin_vertex>
      vec2 axle=vec2(roll.y,sign(position.z)*1.38);
      transformed.yz=axle+rolling*(position.yz-axle);
      vehiclePart=enamel;
    `)
    shader.fragmentShader=`
      varying float vehiclePart;
      uniform float carStreet;
      uniform samplerCube carProbe;
    `+shader.fragmentShader.replace('#include <clearcoat_normal_fragment_begin>',`
      if(vehiclePart>1.5){
        roughnessFactor=.15;
        metalnessFactor=.34;
      }else if(vehiclePart>.5){
        roughnessFactor=.3;
        metalnessFactor=.2;
      }else{
        roughnessFactor=.56;
      }
      #include <clearcoat_normal_fragment_begin>
    `).replace('#include <opaque_fragment>',`
      if(vehiclePart>.5){
        vec3 eye=isOrthographic?vec3(0.,0.,1.):normalize(vViewPosition);
        vec3 ray=inverseTransformDirection(reflect(-eye,normal),viewMatrix);
        float fresnel=pow(1.-abs(clamp(dot(eye,normal),-1.,1.)),3.);
        vec3 reflected=mix(vec3(.071,.083,.094),vec3(.68,.83,.98),smoothstep(-.085,.48,ray.y))*(1.-actorNight*.94);
        if(carStreet>.5)reflected=textureLod(carProbe,ray,vehiclePart>1.5?.95:2.2).rgb;
        if(vehiclePart>1.5)outgoingLight=mix(outgoingLight*.60,reflected,.36+.38*fresnel);
        else outgoingLight+=reflected*(.038+.16*fresnel);
      }
      #include <opaque_fragment>
    `)
  }
  return material
}
