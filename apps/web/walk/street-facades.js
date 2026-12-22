import {DataTexture,RedFormat} from 'three'
import {isWindow} from '../night-windows.js'

// Visual approximations only. Keep the exported finishes, texture scales,
// normals and openings. Never give signs, vegetation or paving a wall finish.
function finish(obj,buildings){
  const {material:m,userData:d}=obj
  if(!m?.isMeshStandardMaterial)return
  if(isWindow(obj))return 'glass'
  if(d.layer==='Sign'&&d.ranges&&/^(Steel|Graphite|Brass|Alu|Obsidian)$/.test(m.name))return 'sign'
  if(d.layer==='Sign'&&d.ranges&&/^(Frame|PearlWhite|Navy|Blue|Crimson|Green|Yellow|Ochre|Aqua)$/.test(m.name))return 'lacquer'
  if(!buildings[obj.name]?.height&&!(d.ranges&&/^(Facade|Entry|Elevation|Trim|Glazing|Foundation|Detail)$/.test(d.layer)))return
  if(/^(Steel|Zinc|Graphite|Brass|Alu|Obsidian)$/.test(m.name))return 'metal'
  if(m.name==='Stone')return d.layer==='Foundation'?'plinth':'granite'
  if(/^(Brick|DarkBrick|WhiteBrick|Ivory|Sand|Clay)$/.test(m.name))return 'brick'
  if(/^(Concrete|Building|Frame|PearlWhite)$/.test(m.name))return 'mineral'
}

// Only ground-level, outward-facing glass within reviewed bearings receives
// a site-specific look. See packages/gis/v42-building-detail.md. Angles are
// facade normals, clockwise from north in the exported GLB.
const fronts={
  B_13673:[1,118], B_3114:[1,122], B_12456:[1,208],
  B_12873:[2,197], B_11211:[3,328], B_11711:[3,211,220],
  B_12292:[4,159,165,170,75,255],
}
function lobbyProfile(id,n,a){
  const front=fronts[id]
  if(!front)return 0
  const bearing=(360+Math.atan2(n.getX(a),-n.getZ(a))*180/Math.PI)%360
  for(let i=1;i<front.length;i++)if(Math.abs(bearing-front[i])<2)return front[0]
  return 0
}

// One byte per original glass vertex. Local pane corners and subtle coating
// variation follow real four-sided glass, never a grid projected over a wall.
// A window meeting shared geometry is left alone. No mesh attributes change.
function paneTable(obj,buildings){
  const {index,attributes:{position:p,normal:n}}=obj.geometry
  if(!index||!n||!p)return null
  const rows=Math.ceil(p.count/1024),cells=new Uint8Array(rows*1024)
  const uses=new Uint8Array(p.count)
  for(let i=0;i<index.count;i++)uses[index.getX(i)]++
  let found=false
  for(const [id,[first,count]] of Object.entries(obj.userData.ranges)){
    const b=buildings[id],grade=b?.groundM-55
    const home=/^0[12]/.test(b?.bdType)
    for(let i=first;i+5<first+count;i+=3){
      const a=index.getX(i)
      if(index.getX(i+1)!==a+1||index.getX(i+2)!==a+2||index.getX(i+3)!==a||
         index.getX(i+4)!==a+2||index.getX(i+5)!==a+3)continue
      i+=3
      if(uses[a]!==2||uses[a+1]!==1||uses[a+2]!==2||uses[a+3]!==1||Math.abs(n.getY(a))>.14)continue
      const h=p.getY(a+2)-p.getY(a)
      if(Math.abs(h)<.43||Math.abs(h)>8||Math.abs(p.getY(a+1)-p.getY(a))>.23||
         Math.abs(p.getY(a+2)-p.getY(a+3))>.23)continue
      const dx=p.getX(a+1)-p.getX(a),dz=p.getZ(a+1)-p.getZ(a)
      const w2=dx*dx+dz*dz
      if(w2<.1)continue
      // Two bits select coating only, workroom, home or lobby. Retain
      // coating alone on spandrels, narrow doors and spanning sheets.
      const low=Math.min(p.getY(a),p.getY(a+2))-grade
      const mid=low+.5*Math.abs(h)
      const room=b?.height&&mid>=-.4&&mid<=b.height+.5&&Math.abs(n.getY(a))<=.12&&
        w2>=.25&&w2<=64&&Math.abs(h)>=1.12&&Math.abs(h)<=6.3
      const type=!room?0:low<.75&&Math.abs(h)>2.05?3:home?2:1
      const random=(Math.imul(a+3,0x9e3779b1)>>>24)%15
      const seed=type===3?3*lobbyProfile(id,n,a)+random%3:random
      const flip=(h<0?2:0)+(dx*n.getZ(a)-dz*n.getX(a)<0?1:0)
      for(let j=0;j<4;j++)cells[a+j]=(1+seed+15*type)*4+((j<2?j:5-j)^flip)
      found=true
    }
  }
  if(!found)return null
  const table=new DataTexture(cells,1024,rows,RedFormat)
  table.needsUpdate=true
  return table
}

const noise=`
  float gcWallHash(vec2 v){
    vec3 h=fract(v.xyx*vec3(.1031,.11369,.13787));
    h+=dot(h,h.yzx+19.19);
    return fract((h.x+h.y)*h.z)-.5;
  }
  float gcWallNoise(vec2 p){
    vec2 f=fract(p),q=floor(p);
    f=f*f*(3.-2.*f);
    return mix(mix(gcWallHash(q),gcWallHash(q+vec2(1,0)),f.x),
               mix(gcWallHash(q+vec2(0,1)),gcWallHash(q+1.),f.x),f.y);
  }
`

function wall(kind){
  if(kind==='lacquer')return `
    float focus=1.-smoothstep(.01,.075,length(fwidth(vWallMetres)));
    if(wallAmount*focus>0.){
      // Retain the actual letter contours and albedo. A grazing varnish
      // highlight follows the existing bevels without adding an emissive.
      float glancing=1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.);
      float gloss=.28+.12*glancing+.035*gcWallNoise(vWallMetres*9.);
      roughnessFactor=mix(roughnessFactor,gloss,.76*wallAmount*focus);
    }
  `
  // Existing sign casings and metal letters only. Keep the exported
  // lettering, colour, illumination and mounting surface untouched.
  if(kind==='sign')return `
    float fine=1.-smoothstep(.003,.028,length(fwidth(vWallMetres)));
    if(wallAmount>0.){
      float brush=gcWallNoise(vWallMetres*vec2(5.,92.))*fine;
      roughnessFactor=mix(roughnessFactor,clamp(.31+.19*brush+.07*gcWallNoise(vWallMetres*3.),.2,.5),wallAmount*.65);
      normal=normalize(normal+.035*wallAmount*wallUp*brush);
    }
  `
  const metal=kind==='metal',stone=kind==='granite'||kind==='plinth'
  return `
    vec2 wallPx=fwidth(vWallMetres);
    float footprint=max(wallPx.x,wallPx.y);
    if(wallAmount>0.){
      vec2 p=vWallMetres;
      float macro=gcWallNoise(p*vec2(.37,.65));
      float rain=gcWallNoise(p*vec2(3.65,.38))*.7+gcWallNoise(p*vec2(11.,.81))*.3;
      float residue=smoothstep(.07,.38,rain+.28*macro);
      float micro=1.-smoothstep(.003,.029,footprint);
      ${metal?`
        // Brushed finish, with coherent variation in the direction of extrusion.
        float hair=gcWallNoise(p*vec2(83.,3.))*micro;
        diffuseColor.rgb*=1.+wallAmount*(.105*macro+.17*hair-.067*residue);
        roughnessFactor=mix(roughnessFactor,clamp(.31+.12*rain+.19*hair+.07*residue,.19,.55),wallAmount);
        normal=normalize(normal+wallTangent*(.032*hair+.006*rain)*wallAmount);
      `:`
        // Preserve the Blender PBR relief. Grain and rain modify its response
        // only at resolved scales, with no added joints or fake courses.
        float grain=gcWallNoise(p*${stone?'84.':'55.'})*micro;
        float chips=gcWallNoise(p*13.)*(1.-smoothstep(.03,.11,footprint));
        float dark=residue*${stone?'.13':'.10'};
        vec3 mineral=vec3(1.+.111*macro+.086*chips+${stone?'.37':'.18'}*grain-dark);
        mineral*=vec3(1.,1.-.014*residue,1.-.029*residue);
        diffuseColor.rgb*=mix(vec3(1.),mineral,wallAmount);
        roughnessFactor=mix(roughnessFactor,clamp(roughnessFactor+${stone?'-.18':'.025'}+.14*grain+.055*rain,.32,.96),wallAmount);
        normal=normalize(normal+wallAmount*(wallTangent*grain+wallUp*chips)*${stone?'.105':'.062'});
      `}
    }
  `
}

// Decorative finishes for the recessed volumes only. Work in metres along
// the facade, so a joint or counter seen through two adjoining panes keeps
// its world position. These are illustrative surfaces, not shop inventories
// or plans. Preserve the original schedule for the night-time light source.
const lobbyFinish=`
          gcShopClarity=roomWeight*(retail?1.:.73);
          float roomY=roomUV.y*size.y;
          float roomX=hall.x;
          // Reveal and recessed skirting on the back or side wall.
          float wallSurface=(1.-floorHit)*(1.-ceiling);
          float kick=wallSurface*(1.-smoothstep(.085,.13,roomY));
          float seamWidth=clamp(max(worldPx.x,worldPx.y),.006,.08);
          vec2 joint=abs(fract(hall/vec2(1.2,.9)+.5)-.5)*vec2(1.2,.9);
          float grout=1.-smoothstep(.001,.005+seamWidth,min(joint.x,joint.y));
          float tile=floorHit*grout*fine*min(1.,.013/seamWidth);
          float baseShade=1.-.57*kick-.34*tile;
          float cove=wallSurface*smoothstep(.73,.988,roomUV.y)*(1.-column);
          float detailLight=baseShade+.51*cove;
          room=room*baseShade+vec3(.101,.078,.056)*cove;
          // A continuous finish on the rear wall and a second plane in
          // front of it give the existing windows depth as the eye moves.
          if(retail||warmHall||tallHall||arcade){
            float batten=fine*(.5+.5*cos(roomX*(retail?44.:28.)));
            float wood=wallSurface*backWall*(1.-column);
            vec3 timber=arcade||tallHall?vec3(.087,.117,.146):vec3(.187,.104,.058);
            room+=timber*wood*(.54+.46*batten)*(.42+.58*roomUV.y);
            detailLight+=wood*(.13*batten-.08);
            // A shallow shelf and rear glow appear only on the reviewed
            // retail bearings. Gaps and joints never project onto a sign.
            if(retail){
              float bay=abs(fract(roomX/1.45)-.5);
              float rack=wood*step(.32,roomY)*step(roomY,2.19)*fine;
              float pitch=fract((roomY-.32)/.47);
              float rail=1.-smoothstep(.41,.485,bay);
              float ledge=(1.-smoothstep(.026,.092,pitch))*rail;
              float glow=smoothstep(.52,.96,pitch)*rail;
              float relief=rack*(.39*glow+.19*ledge-.27*(1.-rail));
              room+=vec3(.61,.42,.24)*relief;
              detailLight+=relief;
            }
            // Short return at the end of each run. The top surface is
            // intersected independently from the vertical front panel.
            float deskZ=retail?1.02:arcade?2.13:1.7;
            float deskH=retail?.94:.81;
            float over=uv.y*size.y-deskH;
            float deskDepth=max(deskZ,over/max(.0001,-slope.y*size.y));
            vec2 deskPoint=vec2(vWallMetres.x,uv.y*size.y)+slope*size*deskDepth;
            float span=retail?3.8:6.2;
            float section=abs(fract(deskPoint.x/span)-.5);
            float segment=1.-smoothstep(.31,.323,section);
            float ahead=1.-smoothstep(depth-.02,depth+.02,deskDepth);
            float inside=1.-smoothstep(deskH,deskH+.02,deskPoint.y);
            float place=segment*ahead*inside*smoothstep(0.,.05,deskPoint.y)
              *(1.-smoothstep(deskZ+.53,deskZ+.58,deskDepth));
            float slab=smoothstep(deskH-.058,deskH-.026,deskPoint.y);
            float rib=.5+.5*cos(74.*deskPoint.x)*fine;
            float feet=smoothstep(.05,.15,deskPoint.y);
            float casing=(.32+.48*feet+.2*rib);
            vec3 desk=mix(.8*timber*casing,vec3(.29,.275,.24),slab);
            float revealWeight=place*(1.-column);
            room=mix(room,desk,revealWeight);
            detailLight=mix(detailLight,.22*casing+.55*slab,revealWeight);
          }
          gcRoomTransmission*=mix(1.,max(.08,detailLight),roomWeight);
`

const glass=`
    vec2 edge=min(vPaneFinish.xy,1.-vPaneFinish.xy);
    vec2 px=fwidth(vPaneFinish.xy),worldPx=fwidth(vWallMetres);
    float clarity=1.-smoothstep(.035,.39,max(px.x,px.y));
    if(wallAmount>0. && vPaneFinish.z>=0.){
      // A small change of normal bends the existing street reflection.
      // Its direction is fixed to each actual pane, not the viewer.
      vec2 bow=(vPaneFinish.xy-.5)*(.003+.007*vPaneFinish.z);
      float drip=gcWallNoise(vWallMetres*vec2(12.,.49));
      float dust=(1.-smoothstep(.0,.11,edge.y))*(.5+drip)*clarity;
      float film=wallAmount*(1.-.26*gcFacadeNight);
      normal=normalize(normal+film*(wallTangent*(bow.x+.001*drip)+wallUp*bow.y));
      roughnessFactor+=film*(.014+.036*vPaneFinish.z+.11*dust);
      metalnessFactor*=1.-film*.13;
      vec2 gasket=1.-smoothstep(vec2(0.),vec2(.023,.015)+.5*px,edge);
      float shade=1.-.31*max(gasket.x,gasket.y)*clarity;
      wallTint=mix(vec3(1.),vec3(.92,.98,1.035)*shade*(.84+.26*vPaneFinish.z-.12*dust),film);
      // Illustrative room behind an exported quad. Intersect the eye ray
      // with a recessed box in metres. Nothing changes the collision mesh.
      float roomWeight=wallAmount*clarity*smoothstep(.0,.055,min(edge.x,edge.y));
      if(vPaneFinish.w>.5 && roomWeight>.0){
        vec2 uv=vPaneFinish.xy;
        float seed=vPaneFinish.z;
        bool lobby=vPaneFinish.w>2.5;
        bool home=!lobby&&vPaneFinish.w>1.5;
        bool retail=vPaneFinish.w>3.5&&vPaneFinish.w<4.5;
        bool warmHall=vPaneFinish.w>4.5&&vPaneFinish.w<5.5;
        bool tallHall=vPaneFinish.w>5.5&&vPaneFinish.w<6.5;
        bool arcade=vPaneFinish.w>6.5;
        vec2 size=clamp(worldPx/max(px,vec2(.000001)),vec2(.5,1.),vec2(8.,6.3));
        vec3 eye=normalize(vViewPosition);
        float incidence=max(.09,dot(eye,nonPerturbedNormal));
        roomWeight*=smoothstep(.12,.72,incidence);
        vec2 slope=-vec2(dot(eye,wallTangent),dot(eye,wallUp))/(size*incidence);
        vec2 hit=mix(uv,1.-uv,step(vec2(0.),slope))/max(abs(slope),vec2(.00001));
        float back=(tallHall?5.35:warmHall?4.65:retail?2.85:lobby?3.65:2.12)+.7*seed;
        // There is no opaque divider behind each mullion of a glazed hall.
        // Recess the shaded reveal, then let neighbouring panes open into
        // the same apparent space. No projected texture crosses a frame.
        if(lobby)hit.x+=(retail?.52:1.55)/max(abs(slope.x)*size.x,.00001);
        float depth=min(back,min(hit.x,hit.y));
        vec2 roomUV=uv+slope*depth;
        float ceiling=step(hit.y,depth+.0001)*step(0.,slope.y);
        float side=step(hit.x,depth+.0001);
        float recess=.53+.17*side+.30*ceiling+.18*(1.-depth/back);
        // Lights recessed into the ceiling and an occasional column
        // between the storefront and the back wall, both with parallax.
        float strip=abs(fract(depth/back*3.+.26*seed)-.5);
        float lamp=ceiling*(1.-smoothstep(.048,.089,strip))*
          (1.-smoothstep(.32,.36,abs(roomUV.x-.5)))*(1.-smoothstep(.009,.035,px.y));
        float columnZ=.6+.96*seed;
        float column=(!lobby||seed<.54)?0.:smoothstep(columnZ-.04,columnZ+.04,depth)*
          (1.-smoothstep(.10,.13,abs(uv.x+slope.x*columnZ-(.17+.61*seed))*size.x));
        vec2 curtainUV=uv+.12*slope;
        float fabric=0.;
        if(home){
          float pleat=.73+.14*cos(curtainUV.x*size.x*58.)*(1.-smoothstep(.01,.05,worldPx.x));
          fabric=pleat*(1.-smoothstep(.10+.21*seed,.12+.21*seed,min(curtainUV.x,1.-curtainUV.x)));
        }else if(!lobby&&seed>.35){
          float slat=.58+.11*cos(curtainUV.y*size.y*112.)*(1.-smoothstep(.008,.024,worldPx.y));
          fabric=slat*smoothstep(.42+.54*seed,.44+.54*seed,curtainUV.y);
        }
        float transmission=mix(recess+lamp*1.7,.24,column)*(1.-.69*fabric);
        gcRoomTransmission=mix(1.,transmission,roomWeight);
        vec3 room=vec3(.067,.075,.083)*mix(recess,.39,column)+
          vec3(.21,.196,.163)*fabric+vec3(.47,.42,.34)*lamp*(1.-column);
        if(lobby){
          vec2 hall=vec2(vWallMetres.x+slope.x*size.x*depth,depth);
          float fine=1.-smoothstep(.012,.075,max(worldPx.x,worldPx.y));
          float floorHit=step(hit.y,depth+.0001)*(1.-ceiling);
          float grain=gcWallNoise(hall*vec2(7.4,1.3))*fine;
          float lightPool=pow(.5+.5*cos(hall.y*3.9),3.)*(.6+.4*cos(hall.x*2.2));
          float reflection=floorHit*(.23+.35*lightPool+.12*grain);
          float louver=warmHall?ceiling*fine*(.5+.5*cos(hall.x*39.)):0.;
          float backWall=smoothstep(back-.18,back,depth);
          float reveal=backWall*(1.-smoothstep(.0,.14,min(roomUV.y,1.-roomUV.y)));
          float reflectance=1.-.21*reveal-.23*louver+.22*reflection;
          vec3 colour=retail?vec3(1.31,1.07,.82):warmHall?vec3(1.25,1.19,1.04):
            tallHall?vec3(1.09,1.17,1.21):arcade?vec3(.93,1.14,1.33):vec3(1.);
          room=colour*(room*reflectance+vec3(.18,.16,.13)*reflection*(1.-column));
          gcRoomTransmission*=mix(1.,reflectance,roomWeight);
          wallTint*=1.-roomWeight*(retail?.17:tallHall?.125:.06);
          ${lobbyFinish}
        }
        wallTint*=1.-.35*roomWeight;
        gcRoomLight=roomWeight*room*(1.-gcFacadeNight);
      }
    }
`

function enhance(source,kind,table,active,night){
  const copy=source.clone(),before=source.onBeforeCompile,key=source.customProgramCacheKey()
  copy.customProgramCacheKey=()=>key+'-street-finish-'+kind
  copy.onBeforeCompile=function(shader,renderer){
    before.call(this,shader,renderer)
    shader.uniforms.gcFacadeActive=active
    const pane=kind==='glass'
    const shared='varying vec2 vWallMetres; varying float vWallFace;\n'+(pane?'varying vec4 vPaneFinish;\n':'')
    if(pane){
      shader.uniforms.gcPaneFinish={value:table}
      shader.uniforms.gcFacadeNight=night
    }
    shader.vertexShader=shared+(pane?'uniform highp sampler2D gcPaneFinish;\n':'')+
      shader.vertexShader.replace('#include <worldpos_vertex>',`
        #include <worldpos_vertex>
        {
          vec3 p=(modelMatrix*vec4(transformed,1.)).xyz;
          vec3 n=normalize(mat3(modelMatrix)*normal);
          vWallMetres=vec2(dot(p.xz,vec2(n.z,-n.x)),p.y);
          vWallFace=1.-smoothstep(.12,.55,abs(n.y));
          ${pane?`
            float code=floor(texelFetch(gcPaneFinish,ivec2(gl_VertexID%1024,gl_VertexID/1024),0).r*255.+.5);
            float id=floor(code*.25)-1.;
            float kind=floor(id/15.);
            float seed=mod(id,15.);
            float variation=kind==3.?fract(.12+seed*.371):seed/14.;
            vPaneFinish=vec4(mod(code,2.),mod(floor(code*.5),2.),id<0.?-1.:variation,
              kind==3.?3.+floor(seed/3.):kind);
          `:''}
        }
      `)
    const anchor='#include <clearcoat_normal_fragment_begin>'
    shader.fragmentShader=shared+noise+'uniform float gcFacadeActive;\n'+
      (pane?'#define GC_WALK_ROOMS\nuniform float gcFacadeNight;\n':'')+shader.fragmentShader.replace(anchor,`
        ${pane?'vec3 wallTint=vec3(1.),gcRoomLight=vec3(0.); float gcRoomTransmission=1.,gcShopClarity=0.;':''}
        {
          float wallAmount=gcFacadeActive*vWallFace*(1.-smoothstep(28.,135.,length(vViewPosition)));
          vec3 wallUp=viewMatrix[1].xyz;
          vec3 wallTangent=cross(wallUp,nonPerturbedNormal);
          ${pane?glass:wall(kind)}
        }
        ${anchor}
      `)
    // After daylight's reflection sample, before cityFinishes adds interior glow.
    if(pane)shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',
      'outgoingLight*=wallTint;\noutgoingLight+=gcRoomLight;\n#include <opaque_fragment>')
  }
  if(table)copy.addEventListener('dispose',()=>table.dispose())
  return copy
}

// Wrap the daylight hooks once, before cityFinishes and index streaming.
// Map, inspection and street share the meshes but never these variants.
export function streetFacades(objects,buildings,climate,active){
  const night=climate?.uniforms?.night??{value:0}
  const copies=new Map(),changes=[]
  for(const obj of objects.values()){
    const kind=finish(obj,buildings)
    if(!kind)continue
    const m=obj.material
    const key=kind==='glass'?obj:(kind==='sign'||kind==='lacquer')?kind+'-'+m.uuid:m
    if(!copies.has(key)){
      const table=kind==='glass'?paneTable(obj,buildings):null
      copies.set(key,kind==='glass'&&!table?null:enhance(m,kind,table,active,night))
    }
    if(copies.get(key))changes.push([obj,m,copies.get(key)])
  }
  return {
    start(){for(const [obj,,copy] of changes)obj.material=copy},
    stop(){for(const [obj,original] of changes)obj.material=original}
  }
}
