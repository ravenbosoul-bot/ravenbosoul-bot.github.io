// Sloan's avatar as an R6 rig, drawn as a shadow. Needs three.min.js (global THREE).
// makeAvatar(canvas) returns { size(w,h,dpr), look(x,y), draw(seconds) }.
function makeAvatar(canvas){
  THREE.ColorManagement.enabled=true;
  const T=THREE, r=new T.WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:'high-performance'});
  r.outputEncoding=T.sRGBEncoding; r.autoClear=false; r.setClearColor(0,0);
  const scene=new T.Scene(), cam=new T.PerspectiveCamera(25,1,.1,60);

  /* ---- tones: a shadow, with just enough blue left in it to read the outfit ---- */
  // every material fades from black into light blue towards the feet
  const tone=c=>{const m=new T.MeshLambertMaterial({color:c});m.onBeforeCompile=q=>{
    q.vertexShader=q.vertexShader.replace('#include <common>','#include <common>\nvarying float vUp;').replace('#include <begin_vertex>','#include <begin_vertex>\nvUp=(modelMatrix*vec4(position,1.)).y;');
    q.fragmentShader=q.fragmentShader.replace('#include <common>','#include <common>\nvarying float vUp;').replace('#include <output_fragment>','float low=1.-clamp(vUp/2.9,0.,1.);outgoingLight+=vec3(.02,.24,.6)*low*low*.42;\n#include <output_fragment>')};return m};
  const M={cloth:tone('#010203'),jeans:tone('#020304'),skin:tone('#020b12'),hair:tone('#061a29'),scarf:tone('#04131e')};

  // light comes from behind, so only the edges catch it
  const lamp=(c,i,x,y,z)=>{const l=new T.DirectionalLight(c,i);l.position.set(x,y,z);scene.add(l)};
  lamp('#6fd0ff',5.5,-6,5,-3.6); lamp('#8adcff',5.5,6,5,-3.6); lamp('#6cc6ff',.4,-4,3,7); scene.add(new T.AmbientLight('#4aa6e0',.12));

  /* ---- geometry helpers ---- */
  function block(w,h,d,b=.055){ // a box with bevelled edges
    const g=new T.BoxGeometry(w,h,d,3,3,3),p=g.attributes.position,n=g.attributes.normal,v=new T.Vector3(),q=new T.Vector3(),half=[w/2,h/2,d/2];
    for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i);
      ['x','y','z'].forEach((a,j)=>{const s=half[j];if(Math.abs(v[a])<s*.9)v[a]=Math.sign(v[a])*(s-b);q[a]=T.MathUtils.clamp(v[a],-(s-b),s-b)});
      v.sub(q);if(v.lengthSq())v.normalize();n.setXYZ(i,v.x,v.y,v.z);p.setXYZ(i,q.x+v.x*b,q.y+v.y*b,q.z+v.z*b)}
    return g}
  function merge(list){const pos=[],nor=[];for(let g of list){g=g.index?g.toNonIndexed():g;pos.push(...g.attributes.position.array);nor.push(...g.attributes.normal.array)}
    const m=new T.BufferGeometry();m.setAttribute('position',new T.Float32BufferAttribute(pos,3));m.setAttribute('normal',new T.Float32BufferAttribute(nor,3));return m}
  const part=(g,m,x=0,y=0,z=0)=>{const o=new T.Mesh(g,m);o.position.set(x,y,z);return o};
  const joint=(parent,x,y,z)=>{const j=new T.Group();j.position.set(x,y,z);parent.add(j);return j};

  /* ---- R6 body, in studs: legs 0-2, torso 2-4, head on top ---- */
  const root=new T.Group();scene.add(root);
  const torso=joint(root,0,3,0);torso.add(part(block(2,2,1),M.cloth));
  const arm=s=>{const j=joint(torso,s*1.5,.5,0);j.add(part(block(1.01,.98,1.01),M.cloth,0,.02,0),part(block(.99,1.06,.99),M.skin,0,-.97,0));return j};
  const leg=s=>{const j=joint(root,s*.5,2,0);j.add(part(block(1,2,1),M.jeans,0,-1,0));return j};
  const armL=arm(1),armR=arm(-1),legL=leg(1),legR=leg(-1);

  /* ---- head and hair ---- */
  const neck=joint(torso,0,1,0),skull=joint(neck,0,.62,0);
  skull.add(part(new T.LatheGeometry([[0,-.6],[.42,-.6],[.56,-.52],[.61,-.38],[.61,.38],[.56,.52],[.42,.6],[0,.6]].map(p=>new T.Vector2(...p)),28),M.skin));
  let seed=29;const rnd=(a=0,b=1)=>{seed=(seed*16807)%2147483647;return a+(b-a)*(seed/2147483647)};
  const D=Math.PI/180, locks=[];
  // One lock of hair: a soft, flat ribbon that follows the skull down from its root, then hangs.
  // az/el: root on the head in degrees. drop: how far down it runs, in studs. swirl: sideways drift.
  function lock(az,el,drop,wide,thick,puff,swirl,tip=.05,wave=.03){
    const N=12,S=8,pos=[],idx=[],path=[],p=new T.Vector3();
    let a=az*D,e=el*D;const R=.665+puff,step=drop/N;
    for(let i=0;i<=N;i++){
      const k=i/N,lift=puff*.5*Math.sin(k*Math.PI)+wave*Math.sin(k*5.2+az)*k+tip*k*k*k;
      if(e>0){p.set(Math.sin(a)*Math.cos(e)*(R+lift),.13+Math.sin(e)*(R*.96+lift),Math.cos(a)*Math.cos(e)*(R+lift));e-=step/R}
      else p.set(Math.sin(a)*(R+lift),p.y-step,Math.cos(a)*(R+lift));
      a+=swirl*D/N;path.push(p.clone())}
    for(let i=0;i<=N;i++){
      const k=i/N,t=path[Math.min(N,i+1)].clone().sub(path[Math.max(0,i-1)]).normalize(),out=path[i].clone().sub(new T.Vector3(0,Math.min(.13,path[i].y),0)).normalize();
      const side=new T.Vector3().crossVectors(t,out).normalize(),up=new T.Vector3().crossVectors(side,t).normalize();
      const w=wide*(k<.5?.72+.56*k:Math.pow(Math.max(0,1-Math.pow((k-.5)/.5,1.7)),.8))+.004,h=thick*(k<.5?1:Math.sqrt(Math.max(0,1-Math.pow((k-.5)/.5,2))))+.004;
      for(let j=0;j<S;j++){const q=j/S*Math.PI*2;pos.push(path[i].x+side.x*Math.cos(q)*w+up.x*Math.sin(q)*h,path[i].y+side.y*Math.cos(q)*w+up.y*Math.sin(q)*h,path[i].z+side.z*Math.cos(q)*w+up.z*Math.sin(q)*h)}}
    for(let i=0;i<N;i++)for(let j=0;j<S;j++){const A=i*S+j,B=i*S+(j+1)%S;idx.push(A,A+S,B,B,A+S,B+S)}
    const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(idx);g.computeVertexNormals();locks.push(g)}
  const row=(n,off,el,drop,wide,puff,test,sw=20,tip=.12)=>{for(let i=0;i<n;i++){const a=((i+off)*360/n+540)%360-180;if(test&&!test(Math.abs(a)))continue;
    lock(a+rnd(-8,8),el+rnd(-7,7),drop*rnd(.8,1.18),wide*rnd(.82,1.15),.06,puff+rnd(-.02,.05),rnd(-sw,sw),tip*rnd(.3,1.7),rnd(.01,.045))}};
  // from the neck up, so each layer falls over the one below
  row(17,.5,12,.7,.15,.05,a=>a>64,16,.16);
  row(17,0,30,.8,.155,.1,a=>a>60,20,.2);
  row(16,.5,46,.8,.16,.15,a=>a>50,24,.2);
  for(const s of[-1,1])for(let i=0;i<4;i++)lock(s*(50+i*11),32,1.16-i*.08+rnd(-.06,.06),.1,.05,.09,s*rnd(-10,6),rnd(.02,.1));   // sides, down to the jaw
  for(let i=0;i<12;i++)lock(-58+i*10+rnd(-4,4),58+rnd(-5,5),rnd(.76,1.06),rnd(.095,.13),.05,.1+rnd(-.02,.03),rnd(8,30),rnd(0,.08),.035); // fringe, swept to one side
  row(15,.25,62,.72,.16,.2,null,34,.2);
  row(11,.6,76,.62,.165,.235,null,44,.18);
  for(let i=0;i<9;i++)lock(rnd(-180,180),rnd(80,89),rnd(.5,.8),rnd(.13,.17),.06,.25+rnd(0,.05),rnd(-50,50),rnd(.02,.14)); // crown
  const cap=new T.SphereGeometry(.7,22,14,0,Math.PI*2,0,Math.PI*.46).scale(1.02,1.16,1.02).translate(0,.13,0);
  const hair=part(merge([cap,...locks]),M.hair);skull.add(hair);

  /* ---- scarf: two wraps and two tails that swing ---- */
  const wrap=(R,t,y,rx,rz)=>{const g=new T.TorusGeometry(R,t,9,30).rotateX(Math.PI/2).scale(1.06,1.15,.92);g.rotateX(rx);g.rotateZ(rz);g.translate(0,y,0);return g};
  neck.add(part(merge([wrap(.62,.2,.1,.1,-.1),wrap(.66,.17,-.02,.24,.13)]),M.scarf));
  const tail=(x,len,rz)=>{const j=joint(torso,x,.98,.6);const g=new T.BoxGeometry(.4,len,.13,3,8,1),p=g.attributes.position;for(let i=0;i<p.count;i++){const q=(len/2-p.getY(i))/len;p.setX(i,p.getX(i)*(1+.12*q));p.setZ(i,p.getZ(i)+.05*Math.sin(q*3))}
    g.translate(0,-len/2,0);g.computeVertexNormals();j.add(part(g,M.scarf));j.rotation.z=rz;return j};
  const tailA=tail(-.5,1.42,-.05),tailB=tail(.16,1.3,.05);

  /* ---- drawing: soft blue copy behind, light outline, then the shadow itself ---- */
  const flat=c=>new T.MeshBasicMaterial({color:c}),edge=flat('#ffffff'),ghost=flat('#1c86cf');ghost.transparent=true;ghost.opacity=.5;
  let W=1,H=1,px=1,yaw=0,pitch=0,ty=0,tp=0,last=0;
  function stamp(m,dx,dy){scene.overrideMaterial=m;r.setViewport(dx,dy,W,H);r.render(scene,cam);r.clearDepth()}
  return{
    size(w,h,d){W=w;H=h;px=d;r.setPixelRatio(d);r.setSize(w,h,false);cam.aspect=w/h;const need=6.9,dist=Math.max(need/2/Math.tan(cam.fov*D/2),5.4/2/Math.tan(cam.fov*D/2)/cam.aspect);cam.position.set(-.9,3.5,dist);cam.lookAt(0,3.02,0);cam.updateProjectionMatrix()},
    look(x,y){ty=x*.55;tp=y*.3},
    draw(t,still){
      const dt=Math.min(.05,t-last||0);last=t;
      const b=still?0:Math.sin(t*1.7),b2=still?0:Math.sin(t*1.7-.7),slow=still?0:Math.sin(t*.55);
      yaw+=(ty-yaw)*Math.min(1,dt*7);pitch+=(tp-pitch)*Math.min(1,dt*7);
      root.rotation.y=-.42+slow*.03;
      torso.position.y=3+b*.028;torso.rotation.set(.015+b*.012,slow*.035,slow*.014);
      neck.rotation.set(-.03-b2*.022+pitch,yaw,-.05+slow*.03);
      armR.rotation.set(.14+b2*.05,0,-.03-b2*.022);armL.rotation.set(-.16-b2*.05,0,.04+b2*.022);
      legL.rotation.set(.05,.06,.055);legR.rotation.set(-.09,-.05,-.05);
      tailA.rotation.x=.03+b2*.03;tailB.rotation.x=.02+(still?0:Math.sin(t*1.7-1.1))*.035;tailB.rotation.z=.05+slow*.03;
      r.setViewport(0,0,W,H);r.clear();
      const u=Math.max(1.6,H*.0042),o=H*.03;
      stamp(ghost,-o,-o*.5);
      for(let i=0;i<8;i++)stamp(edge,Math.cos(i*.785)*u,Math.sin(i*.785)*u);
      scene.overrideMaterial=null;r.setViewport(0,0,W,H);r.render(scene,cam);
    }};
}
