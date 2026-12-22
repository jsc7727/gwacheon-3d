// Node-only scene, shader and cache checks. Never open a renderer or a browser.
import assert from 'node:assert/strict'
import * as T from 'three'
import {createWeather} from './weather.js'
import {seasonGround} from '../season-ground.js'
import {streetPaving} from '../walk/street-paving.js'
import {lighting,weights} from '../climate.js'

const env={weather:{value:new T.Vector3()},night:{value:0},twilight:{value:0},seasons:{value:weights(1)}}
const scene=new T.Scene(),sun=new T.DirectionalLight(0xffe0cc,3),fill=new T.HemisphereLight(0xaaccee,0xddddee,.71)
const skyUniforms=Object.fromEntries(['horizon','zenith','glow','vapour'].map(key=>[key,{value:new T.Color(0x96c7fe)}]))
const sky=new T.Mesh(new T.SphereGeometry(5),new T.ShaderMaterial({uniforms:skyUniforms}))
scene.add(sun,fill,sky)
const map=new T.OrthographicCamera(-1120,1120,700,-700,1,9000)
const street=new T.PerspectiveCamera(64,16/9,.095,1650)
street.position.set(0,1.6,0)
map.position.set(-500,1520,1900)
const focus=new T.Vector3(0,0,32)
const objects=new Map()
function mesh(name,m){
  const obj=new T.Mesh(new T.PlaneGeometry(),typeof m==='string'?new T.MeshStandardMaterial():m)
  obj.name=name
  if(typeof m==='string')obj.material.name=m
  objects.set(name,obj)
  scene.add(obj)
  return obj
}
const asphalt=mesh('Roads','Road'),paving=mesh('Road_Paving','Paving')
const deck=mesh('Roof_Paving',paving.material),paint=mesh('Road_Cross','Cross')
const river=mesh('Water','Water'),pond=mesh('GardenParts_Water','Water')
const normal=asphalt.material.normalMap=new T.Texture(),active={value:1}
asphalt.material.onBeforeCompile=shader=>streetPaving(shader,asphalt.material,active)
seasonGround(asphalt,asphalt.material,env)
const sources=new Map([...objects.values()].map(obj=>[obj,[obj.geometry,obj.material]]))
const originalSky=()=>Object.values(skyUniforms).map(u=>u.value.toArray())
const initial=originalSky()
const probe={value:new T.CubeTexture()}
const weather=createWeather(env,objects)
let frames=0,last
const renderer={
  domElement:{width:1280},autoClear:true,
  render(group,cam){
    frames++
    assert.equal(this.autoClear,false)
    assert.notEqual(group,scene)
    assert(cam===map||cam===street)
    if(last)assert.equal(group,last)
    last=group
  }
}
let wet
for(const camera of [map,street]){
  const walking=camera===street
  const bg=scene.background=walking?null:new T.Color(0xe5edf1)
  const fog=scene.fog=walking?new T.Fog(0xb4c9de,65,1080):null
  for(const hour of [6,13,18,22]){
    const light=lighting(hour)
    env.night.value=light.night
    env.twilight.value=light.twilight
    weights(hour===13?1:3,env.seasons.value)
    for(const [rain,snow,haze] of [[0,0,0],[1,0,0],[0,1,0],[0,0,1],[.5,.25,.1]]){
      env.weather.value.set(rain,snow,haze)
      weather.begin(scene,camera,sun,walking?null:fill,focus,1,walking?probe:undefined)
      assert.equal(weather.moving(),!!(rain||snow))
      if(rain||snow||haze){
        assert(scene.fog!==fog&&scene.fog.isFog&&scene.fog.near<scene.fog.far)
        assert(sun.intensity<3&&fill.intensity>.71)
        if(walking)assert.notDeepEqual(originalSky(),initial)
        else assert.notEqual(scene.background,bg)
      }else assert.equal(scene.fog,fog)
      if(rain){
        assert.notEqual(paving.material,deck.material)
        assert.equal(asphalt.material.normalMap,normal)
        if(wet)assert.equal(asphalt.material,wet)
        wet=asphalt.material
        const shader={...T.ShaderLib.standard,uniforms:{}}
        wet.onBeforeCompile(shader)
        assert.equal(shader.uniforms.gcWeather,env.weather)
        assert.equal(shader.uniforms.gcGroundSeasons,env.seasons)
        assert.equal(shader.uniforms.walkPaving,active)
        assert.equal(shader.uniforms.gcWetProbe.value,walking?probe.value:null)
        assert.equal(shader.uniforms.gcWetProbeReady.value,Number(walking))
        const f=shader.fragmentShader
        assert(f.indexOf('float wetDepth')>f.indexOf('float skyFacing'))
        assert(f.indexOf('float wetDepth')<f.indexOf('#include <lights_physical_fragment>'))
        assert(f.includes('textureLod(gcWetProbe'))
      }else assert.equal(paving.material,deck.material)
      assert.equal(paint.material,sources.get(paint)[1])
      weather.end()
      assert.equal(scene.background,bg)
      assert.equal(scene.fog,fog)
      assert.equal(sun.intensity,3)
      assert.equal(fill.intensity,.71)
      assert.equal(scene.environmentIntensity,1)
      assert.deepEqual(originalSky(),initial)
      for(const [o,[g,m]] of sources){
        assert.equal(o.geometry,g)
        assert.equal(o.material,m)
      }
      const n=frames
      weather.render(renderer,camera,12.5)
      assert.equal(frames,n+Number(!!(rain||snow)))
      assert.equal(renderer.autoClear,true)
      if(!rain&&!snow)continue
      const [particles,stream,basin]=last.children
      assert.equal(last.children.length,3)
      assert(particles.material.depthTest&&!particles.material.depthWrite)
      assert(particles.geometry.instanceCount<=9600)
      assert.equal(particles.material.uniforms.seconds.value,12.5)
      assert.equal(basin.geometry,pond.geometry)
      assert.equal(stream.geometry,river.geometry)
      assert.equal(stream.visible,!!rain&&walking)
      assert.equal(basin.visible,!!rain&&walking)
    }
  }
}
river.visible=false
weather.render(renderer,street,35)
assert.equal(last.children[1].visible,false)
const failed={...renderer,render(){throw Error('interrupted')}}
assert.throws(()=>weather.render(failed,map,1),/interrupted/)
assert.equal(failed.autoClear,true)
const media=globalThis.matchMedia
try{
  globalThis.matchMedia=()=>({matches:true})
  const reduced=createWeather(env,objects)
  last=null
  reduced.render(renderer,street,64)
  const particles=last.children[0]
  assert.equal(particles.material.uniforms.seconds.value,0)
  assert(particles.geometry.instanceCount<=4800)
}finally{
  if(media)globalThis.matchMedia=media
  else delete globalThis.matchMedia
}
console.log('Weather: clear bypass, rain/snow instancing, water isolation, fog, 4 light presets, material hooks, camera transitions and restoration passed')
