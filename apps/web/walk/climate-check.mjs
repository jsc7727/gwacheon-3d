// Node only. Exercise the shared map lighting without creating a GPU context.
import assert from 'node:assert/strict'
import * as T from 'three'
import {lighting,weights} from '../climate.js'
import {daylight} from './daylight.js'

const scene=new T.Scene(),cam=new T.PerspectiveCamera()
const sun=new T.DirectionalLight(0xfff2dc,2.28)
const fill=new T.HemisphereLight(0xd8eaff,0xe6e1d7,1.06)
sun.position.set(-970,1420,760)
scene.add(sun,sun.target,fill)
const bg=scene.background=new T.Color(0xdce6e9)
const fog=scene.fog=new T.Fog(0x112233,10,180)
scene.environmentIntensity=.58
const renderer={toneMapping:T.NoToneMapping,toneMappingExposure:1,shadowMap:{},extensions:{has:()=>false}}
const map={bounds:[-850,-800,850,750],poles:[],walls:[],streets:[]}
const climate={state:{hour:13},uniforms:{seasons:{value:weights(1)}}}
const before=()=>[sun.color.getHex(),sun.intensity,sun.position.toArray(),sun.target.position.toArray(),
  fill.color.getHex(),fill.groundColor.getHex(),fill.intensity,renderer.toneMapping,renderer.toneMappingExposure]
const original=before()
const standard=()=>new T.FogExp2(0xe3edf4,.00292)
const ultra=()=>new T.Fog(0xb4c9de,65,1080)
const samplePoint=new T.Vector3(30,7,42)
const oldDOM=globalThis.document,oldMedia=globalThis.matchMedia
const oldProbe=T.CubeCamera.prototype.update
let captured=0
try{
  globalThis.matchMedia=()=>({matches:true})
  globalThis.document={createElement:()=>({getContext:()=>({
    fillRect(){},scale(){},translate(){},beginPath(){},moveTo(){},lineTo(){},fill(){},stroke(){}
  })})}
  const street=daylight(scene,renderer,new Map(),map,undefined,climate)
  const sky=scene.children.find(o=>o.material?.isShaderMaterial)
  const u=sky.material.uniforms
  T.CubeCamera.prototype.update=function(r,s){
    assert.equal(r,renderer)
    assert.equal(s,scene)
    assert.ok(sky.visible&&sky.position.equals(this.position))
    assert.equal(scene.background,null)
    if(climate.state.hour===22)assert.equal(u.glow.value.getHex(),0)
    captured++
  }
  for(const [hour,season] of [[13,1],[6,0],[18,2],[22,3],[18.25,1],[13,1]]){
    climate.state.hour=hour
    weights(season,climate.uniforms.seasons.value)
    const light=lighting(hour)
    cam.position.set(0,2,0)
    street.start(true)
    scene.fog=ultra()
    street.enable(true)
    assert.ok(sky.visible&&street.direction.equals(light.direction))
    assert.equal(u.lightDirection.value,street.direction)
    assert.ok(sun.color.equals(light.sun))
    sun.target.position.copy(samplePoint)
    sun.position.copy(samplePoint).add(street.direction)
    street.update(cam,0,0,2,0)
    const first=before(),colour=scene.fog.color.clone(),count=captured
    for(let i=1;i<60;i++)street.update(cam,0,0,2,i*16)
    assert.deepEqual(before(),first)
    assert.ok(scene.fog.color.equals(colour)&&sky.position.equals(cam.position))
    assert.equal(captured,count+1,'A static clock should not trigger new probes')
    if(hour===13){
      assert.equal(colour.getHex(),0xb4c9de)
      assert.equal(sun.intensity,2.28)
      assert.equal(fill.intensity,1.06)
      assert.equal(renderer.toneMappingExposure,.98)
      assert.equal(scene.environmentIntensity,.58)
      assert.deepEqual(u.zenith.value.toArray(),[.085,.30,.65])
    }else if(hour===22){
      assert.equal(colour.getHex(),0x35496b)
      assert.ok(scene.environmentIntensity<.05&&fill.intensity<.4&&sun.intensity<.38)
      // A direct entry may receive its HDR after the street camera starts.
      scene.environment=new T.Texture()
      scene.environmentIntensity=.58
      street.update(cam,0,0,2,999)
      assert.ok(scene.environmentIntensity<.05)
    }else{
      assert.equal(Math.sign(street.direction.x),hour<12?1:-1)
      assert.ok(u.horizon.value.r>u.horizon.value.b&&colour.r>colour.b)
    }
    scene.fog=standard()
    street.enable(false)
    street.update(cam,0,0,2,1200)
    assert.equal(renderer.toneMapping,T.NoToneMapping)
    assert.equal(captured,count+1)
    if(hour===22)assert.equal(scene.fog.color.getHex(),0x35496b)
    if(hour===13)assert.equal(scene.fog.color.getHex(),0xe3edf4)
    street.stop()
    assert.equal(scene.background,bg)
    assert.equal(scene.fog,fog)
    assert.equal(fog.color.getHex(),0x112233)
    assert.equal(scene.environmentIntensity,.58)
    assert.ok(!sky.visible)
    assert.deepEqual(before(),original)
  }
  const legacy=daylight(scene,renderer,new Map(),map)
  legacy.start(false)
  assert.ok(legacy.direction.equals(sun.position))
  legacy.stop()
  assert.deepEqual(before(),original)
}finally{
  T.CubeCamera.prototype.update=oldProbe
  if(oldMedia===undefined)delete globalThis.matchMedia
  else globalThis.matchMedia=oldMedia
  if(oldDOM===undefined)delete globalThis.document
  else globalThis.document=oldDOM
}
console.log('Walk light: day, dawn, sunset, night, paused probes, late HDR, quality toggles and restoration passed')
