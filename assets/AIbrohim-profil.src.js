import * as T from 'three';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {RoundedBoxGeometry as RB} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
const cv=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),w,h);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t};
const r=new T.WebGLRenderer({antialias:true,alpha:true});r.setSize(1024,1024);r.setPixelRatio(2);r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=1.1;document.body.append(r.domElement);
const s=new T.Scene(),cam=new T.PerspectiveCamera(28,1,.1,60);cam.position.set(0,.35,10.6);cam.lookAt(0,.08,0);
s.environment=new T.PMREMGenerator(r).fromScene(new RoomEnvironment(),.03).texture;s.environmentIntensity=.5;
const L=(c,i,x,y,z)=>{const l=new T.DirectionalLight(c,i);l.position.set(x,y,z);s.add(l);return l};
const key=L(0xfff1dc,2.6,-3,5,6);key.castShadow=true;key.shadow.mapSize.set(2048,2048);key.shadow.radius=6;key.shadow.bias=-.0005;key.shadow.normalBias=.03;
L(0xff4fa0,4,5,1.5,-3);L(0x38c8ff,4,-5,.5,-3);
const P=(o)=>new T.MeshPhysicalMaterial(o);
const white=P({color:0xf4f1ea,roughness:.22,clearcoat:1,clearcoatRoughness:.1}),gold=P({color:0xf0b93a,metalness:1,roughness:.2}),glass=P({color:0x070b1d,roughness:.08,clearcoat:1}),glow=new T.MeshBasicMaterial({color:0x7df4ff,toneMapped:false});
const g=new T.Group();s.add(g);
const add=(p,geo,m,x=0,y=0,z=0,rx=0,ry=0,rz=0)=>{const o=new T.Mesh(geo,m);o.position.set(x,y,z);o.rotation.set(rx,ry,rz);o.castShadow=o.receiveShadow=true;p.add(o);return o};
// bosh
const head=new T.Group();head.position.y=.3;g.add(head);
add(head,new RB(2.5,1.95,1.9,10,.72),white);
add(head,new RB(2.02,1.34,.5,10,.24),glass,0,-.06,.78);
for(const d of[-1,1]){add(head,new T.CylinderGeometry(.4,.4,.26,48),gold,d*1.3,-.05,0,0,0,Math.PI/2);add(head,new T.CylinderGeometry(.25,.25,.3,48),new T.MeshBasicMaterial({color:0x4fe3ff,toneMapped:false}),d*1.32,-.05,0,0,0,Math.PI/2);
 add(head,new T.TorusGeometry(.235,.075,16,40,Math.PI),glow,d*.48,-.02,1.05);
 add(head,new T.SphereGeometry(.075,20,12),glow,d*.48-.235,-.02,1.05);add(head,new T.SphereGeometry(.075,20,12),glow,d*.48+.235,-.02,1.05);
 const ch=add(head,new T.CircleGeometry(.13,32),new T.MeshBasicMaterial({color:0xff6fae,transparent:true,opacity:.75,toneMapped:false}),d*.76,-.32,1.04)}
add(head,new T.TorusGeometry(.2,.05,14,40,Math.PI),glow,0,-.26,1.05,0,0,Math.PI);
// do'ppi
const pepper=(c,x,y,k,a)=>{c.save();c.translate(x,y);c.rotate(a);c.scale(k,k);c.fillStyle='#fffaf0';c.beginPath();c.moveTo(0,46);c.bezierCurveTo(-46,40,-44,-16,-4,-26);c.bezierCurveTo(16,-32,26,-44,20,-60);c.bezierCurveTo(50,-34,48,36,0,46);c.fill();c.fillStyle='#0d1020';c.beginPath();c.ellipse(4,12,13,19,.2,0,7);c.fill();c.fillStyle='#ffc94a';c.beginPath();c.arc(4,14,7,0,7);c.fill();c.restore()};
const side=cv(1024,300,(c,w,h)=>{c.fillStyle='#0d1020';c.fillRect(0,0,w,h);for(let i=0;i<4;i++)pepper(c,128+i*256,118,1.45,i%2?-.25:.25);
 c.strokeStyle='#fffaf0';c.lineWidth=9;for(let i=0;i<8;i++){c.beginPath();c.arc(64+i*128,h-8,46,Math.PI,0);c.stroke();c.fillStyle='#ffc94a';c.beginPath();c.arc(64+i*128,h-22,12,0,7);c.fill()}});
const topT=cv(512,512,(c,w)=>{c.fillStyle='#0d1020';c.fillRect(0,0,w,w);for(let i=0;i<4;i++){const a=i*Math.PI/2+Math.PI/4;pepper(c,256+Math.cos(a)*145,256+Math.sin(a)*145,1.7,a+Math.PI/2)}c.strokeStyle='#ffc94a';c.lineWidth=6;c.beginPath();c.moveTo(0,256);c.lineTo(512,256);c.moveTo(256,0);c.lineTo(256,512);c.stroke()});
const cap=new RB(2.02,.74,1.84,8,.14);{const p=cap.attributes.position;for(let i=0;i<p.count;i++){const t=(p.getY(i)+.37)/.74,k=1.03-.2*t;const x=p.getX(i),z=p.getZ(i);p.setX(i,x*k);p.setZ(i,z*k);if(t>.9)p.setY(i,p.getY(i)+.24*Math.max(0,1-Math.max(Math.abs(x),Math.abs(z)))*1)}cap.computeVertexNormals()}
const cl=t=>new T.MeshStandardMaterial({map:t,roughness:.75}),S=cl(side),Tt=cl(topT);
const hat=new T.Mesh(cap,[S,S,Tt,S,S,S]);hat.castShadow=hat.receiveShadow=true;hat.position.set(.06,1.17,.02);hat.rotation.set(.1,-.12,-.1);head.add(hat);
// tana: chopon va AI
const body=new T.Group();body.position.y=-1.5;g.add(body);
const atlas=cv(1024,512,(c,w,h)=>{const col=['#12a594','#e8304f','#f7b733','#5b2bd6','#fff6e0'];for(let x=0;x<w;x+=16)for(let y=0;y<h;y+=8){const u=(x%256)/256,z=Math.abs(((y/h*3+(Math.sin(x*.7)*.06))%1)-.5)*2;let i=Math.abs(u-.5)*2<z*.9+.05?(Math.abs(u-.5)*2<z*.5?(Math.abs(u-.5)*2<z*.22?4:2):1):(Math.floor(x/256)%2?0:3);c.fillStyle=col[i];c.fillRect(x,y,17,9)}});
add(body,new T.SphereGeometry(.92,64,48),P({map:atlas,roughness:.35,clearcoat:.5,sheen:1}),0,-.1,0).scale.set(1.05,1,.85);
add(body,new T.CylinderGeometry(.34,.42,.4,40),gold,0,.72,0);
const tx=cv(512,512,(c)=>{c.fillStyle='#070b1d';c.fillRect(0,0,512,512);c.font='900 290px Inter,Arial,sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillStyle='#ffd25e';c.shadowColor='#ffae00';c.shadowBlur=50;c.fillText('AI',256,272)});
add(body,new T.CylinderGeometry(.48,.48,.12,64),gold,0,.16,.74,Math.PI/2-.2);add(body,new T.CircleGeometry(.41,64),new T.MeshBasicMaterial({map:tx,toneMapped:false}),0,.172,.806,-.2);
// qo'llar
for(const d of[-1,1]){const a=new T.Group();a.position.set(d*.72,.2,.1);body.add(a);const up=d>0;
 const q=new T.CatmullRomCurve3([[0,0,0],[d*.62,up?.1:-.2,.15],[d*(up?.98:.9),up?.72:.5,.5]].map(v=>new T.Vector3(...v)));add(a,new T.TubeGeometry(q,30,.13,20),white);
 const e=q.getPoint(1);add(a,new T.SphereGeometry(.25,32,24),gold,e.x,e.y+(up?.06:0),e.z);
 if(up){const st=new T.Shape();for(let i=0;i<10;i++){const R=i%2?.17:.38,b=i*Math.PI/5+Math.PI/2;st[i?'lineTo':'moveTo'](Math.cos(b)*R,Math.sin(b)*R)}add(a,new T.ExtrudeGeometry(st,{depth:.1,bevelSize:.04,bevelThickness:.04}),new T.MeshStandardMaterial({color:0xffb400,emissive:0xff8a00,emissiveIntensity:.35,roughness:.25,metalness:.3}),e.x+.02,e.y+.68,e.z,0,-.2,.15)}}
// kinolenta halqasi
const pics=[['#ff5f8f','#ffb35c'],['#27c7ff','#4a3bff'],['#ffd34d','#ff6a3d'],['#3df0b0','#0b7f9c'],['#c56bff','#ff4f9a'],['#6f8cff','#21e0e0']];
const strip=cv(4096,360,(c,w,h)=>{c.fillStyle='#120d26';c.fillRect(0,0,w,h);for(let i=0;i<12;i++){const x=i*w/12,p=pics[i%6],q=c.createLinearGradient(0,60,0,300);q.addColorStop(0,p[0]);q.addColorStop(1,p[1]);c.fillStyle=q;c.fillRect(x+14,66,w/12-28,228);c.save();c.beginPath();c.rect(x+14,66,w/12-28,228);c.clip();c.fillStyle='#ffffffd0';c.beginPath();c.arc(x+(i%2?230:110),130,30,0,7);c.fill();c.fillStyle='#1a0f3a90';c.beginPath();c.moveTo(x,294);c.lineTo(x+110,170);c.lineTo(x+190,250);c.lineTo(x+250,190);c.lineTo(x+345,294);c.fill();c.restore()}
 for(let x=14;x<w;x+=56.9){for(const y of[16,314])c.clearRect(x,y,30,30)}});
strip.wrapS=T.RepeatWrapping;
const ring=new T.Group();ring.rotation.set(.27,0,-.24);ring.position.y=-1.3;s.add(ring);
const rm=new T.Mesh(new T.CylinderGeometry(2.5,2.5,.62,160,1,true),new T.MeshStandardMaterial({map:strip,emissiveMap:strip,emissive:0xffffff,emissiveIntensity:.45,side:T.DoubleSide,alphaTest:.5,roughness:.35}));rm.rotation.y=.4;ring.add(rm);
// yulduzchalar
const sp=cv(128,128,(c)=>{const q=c.createRadialGradient(64,64,0,64,64,64);q.addColorStop(0,'#fff');q.addColorStop(.25,'#ffffff90');q.addColorStop(1,'#fff0');c.fillStyle=q;c.fillRect(0,0,128,128)});
const gl=(x,y,z,k,c,o=1)=>{const m=new T.Sprite(new T.SpriteMaterial({map:sp,color:c,transparent:true,opacity:o,blending:T.AdditiveBlending,depthWrite:false,toneMapped:false}));m.position.set(x,y,z);m.scale.setScalar(k);s.add(m)};
let sd=7;const rnd=()=>(sd=sd*16807%2147483647)/2147483647;
for(let i=0;i<90;i++)gl((rnd()-.5)*9,(rnd()-.5)*9,-4,.05+rnd()*.16,[0xffffff,0x9fe8ff,0xffc4e6,0xffe2a0][i%4],.9);
gl(1.95,.2,-1,2.6,0xffa020,.8);gl(0,.3,-3,7,0x7a4dff,.5);gl(-.5,.5,1.6,.9,0x40e0ff,.35);gl(.45,.5,1.6,.9,0x40e0ff,.35);
g.rotation.set(.03,-.2,.05);g.position.y=.12;
r.render(s,cam);window.done=1;
