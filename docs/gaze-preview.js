/* Local, in-page gaze estimation. Camera frames never leave the browser. */
(function () {
  'use strict';
  const base = 'https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh@0.4.1633559619/';
  const clamp = x => Math.max(0, Math.min(1, x));
  function solve(rows, values) {
    const m = rows.map((r, i) => [...r, values[i]]);
    for (let i=0;i<3;i++) {
      let p=i;
      for(let j=i+1;j<3;j++) if(Math.abs(m[j][i])>Math.abs(m[p][i])) p=j;
      if(Math.abs(m[p][i])<1e-9) throw Error('Calibration points are too similar.');
      [m[i],m[p]]=[m[p],m[i]];
      const scale=m[i][i]; for(let k=i;k<4;k++) m[i][k]/=scale;
      for(let j=0;j<3;j++) if(j!==i) {
        const f=m[j][i]; for(let k=i;k<4;k++) m[j][k]-=f*m[i][k];
      }
    }
    return m.map(r=>r[3]);
  }
  function fit(samples) {
    const f=samples.map(s=>[1,...s.gaze]);
    const a=Array.from({length:3},(_,i)=>Array.from({length:3},(_,j)=>f.reduce((s,r)=>s+r[i]*r[j],0)));
    return [0,1].map(axis=>solve(a,Array.from({length:3},(_,i)=>f.reduce((s,r,n)=>s+r[i]*samples[n].target[axis],0))));
  }
  function map(model,gaze) {
    return model.map(c=>clamp(c[0]+c[1]*gaze[0]+c[2]*gaze[1]));
  }
  function median(rows) {
    return [0,1].map(i=>{const a=rows.map(r=>r[i]).sort((a,b)=>a-b);return a[Math.floor(a.length/2)];});
  }
  function measurement(points,w,h) {
    const p=i=>[points[i].x*w,points[i].y*h];
    function eye(c1,c2,iris) {
      let a=p(c1),b=p(c2);if(a[0]>b[0]) [a,b]=[b,a];
      const width=Math.hypot(b[0]-a[0],b[1]-a[1]);
      if(width<1e-6) throw Error('Invalid eye landmarks');
      const center=iris.map(p).reduce((s,q)=>[s[0]+q[0]/iris.length,s[1]+q[1]/iris.length],[0,0]);
      return [(center[0]-a[0])/width,(center[1]-(a[1]+b[1])/2)/width];
    }
    const a=eye(33,133,[468,469,470,471,472]),b=eye(362,263,[473,474,475,476,477]);
    return [(a[0]+b[0])/2,(a[1]+b[1])/2];
  }
  if(typeof document==='undefined') {
    if(typeof module!=='undefined') module.exports={fit,map,median,measurement};
    return;
  }
  const section=document.createElement('section');
  section.className='content'; section.id='live-gaze';
  section.innerHTML='<div class="wrap"><div class="kicker"><i></i> Camera experiment</div><h2>Live gaze preview.</h2><p>Calibrate your eyes to move a marker around this webpage. Camera frames stay in your browser. MediaPipe model files load from jsDelivr. Desktop control still requires the Python app.</p><button class="pill primary" id="gaze-start">Start live gaze</button><p id="gaze-status" role="status">Camera off.</p></div>';
  document.querySelector('main').append(section);
  const style=document.createElement('style');
  style.textContent=`
  #gaze-panel{position:fixed;inset:0;z-index:1000;background:#100c20f5;color:#f4efff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:18px;font:16px system-ui;text-align:center}
  #gaze-panel[hidden],#gaze-dot[hidden],#gaze-target[hidden]{display:none}
  #gaze-panel video{width:min(320px,65vw);border-radius:18px;transform:scaleX(-1);background:#211a35}
  #gaze-panel button{border:1px solid #a991ff;border-radius:24px;padding:10px 18px;background:#342658;color:white;cursor:pointer}
  #gaze-panel button:focus-visible{outline:3px solid #7cf5d5}
  #gaze-dot,#gaze-target{position:fixed;z-index:1002;transform:translate(-50%,-50%);border-radius:50%;pointer-events:none}
  #gaze-dot{width:22px;height:22px;border:3px solid #7cf5d5;box-shadow:0 0 18px #7cf5d5}
  #gaze-target{width:22px;height:22px;background:#ffd55f;box-shadow:0 0 18px #ffd55f}
  `; document.head.append(style);
  const panel=document.createElement('div');panel.id='gaze-panel';panel.hidden=true;
  panel.setAttribute('role','dialog');panel.setAttribute('aria-label','Live gaze calibration');
  panel.innerHTML='<strong>Live gaze calibration</strong><video autoplay muted playsinline></video><p role="status"></p><button id="gaze-capture">Capture point</button><button id="gaze-stop">Stop camera</button>';
  document.body.append(panel);
  const dot=document.createElement('div');dot.id='gaze-dot';dot.hidden=true;document.body.append(dot);
  const target=document.createElement('div');target.id='gaze-target';target.hidden=true;document.body.append(target);
  const video=panel.querySelector('video'),status=panel.querySelector('p'),capture=panel.querySelector('#gaze-capture');
  const points=[[.1,.1],[.5,.1],[.9,.1],[.9,.5],[.9,.9],[.5,.9],[.1,.9],[.1,.5],[.5,.5]];
  let stream=null,mesh=null,session=0,history=[],samples=[],model=null,running=false,loading=null,lastDot=null;
  function place(el,p){el.style.left=(p[0]*100)+'vw';el.style.top=(p[1]*100)+'vh';}
  function prompt(){
    if(samples.length<points.length){
      target.hidden=false;place(target,points[samples.length]);capture.hidden=false;
      status.textContent='Look at the yellow dot, then press Space or Capture point ('+(samples.length+1)+'/9).';
    } else {
      target.hidden=true;capture.hidden=true;status.textContent='Calibrated. The green marker follows your estimated gaze within this page.';
    }
  }
  function stop(){
    session++;running=false;model=null;history=[];samples=[];lastDot=null;
    stream?.getTracks().forEach(t=>t.stop());stream=null;video.srcObject=null;
    panel.hidden=true;dot.hidden=true;target.hidden=true;
    document.querySelector('#gaze-status').textContent='Camera off.';
    document.querySelector('#gaze-start').focus();
    // The processing loop closes the mesh after any in-flight frame finishes.
  }
  function loadRuntime(){
    if(window.FaceMesh) return Promise.resolve();
    if(!loading) loading=new Promise((resolve,reject)=>{
      const script=document.createElement('script');script.src=base+'face_mesh.js';script.crossOrigin='anonymous';
      script.onload=()=>window.FaceMesh?resolve():reject(Error('MediaPipe did not load'));
      script.onerror=()=>reject(Error('Could not load MediaPipe'));document.head.append(script);
    }).catch(e=>{loading=null;throw e;});
    return loading;
  }
  async function start(){
    if(running)return;
    if(!navigator.mediaDevices?.getUserMedia){
      document.querySelector('#gaze-status').textContent='Camera requires HTTPS or localhost.';return;
    }
    const id=++session;running=true;panel.hidden=false;capture.hidden=true;status.textContent='Requesting camera permission…';
    let instance=null;
    try {
      const s=await navigator.mediaDevices.getUserMedia({video:{facingMode:'user'},audio:false});
      if(id!==session){s.getTracks().forEach(t=>t.stop());return;}
      stream=s;video.srcObject=s;await video.play();
      status.textContent='Loading local gaze model…';await loadRuntime();if(id!==session)return;
      instance=new window.FaceMesh({locateFile:file=>base+file});mesh=instance;
      instance.setOptions({maxNumFaces:1,refineLandmarks:true,minDetectionConfidence:.6,minTrackingConfidence:.6});
      instance.onResults(result=>{
        if(id!==session)return;
        const face=result.multiFaceLandmarks?.[0];
        if(!face||face.length<478){history=[];dot.hidden=true;lastDot=null;status.textContent='Face not detected. Face the camera in good light.';return;}
        let gaze;
        try{gaze=measurement(face,video.videoWidth,video.videoHeight);}catch{return;}
        history.push(gaze);if(history.length>15)history.shift();
        if(model){
          const p=map(model,gaze);
          lastDot=lastDot?lastDot.map((v,i)=>v+.055*(p[i]-v)):p;
          place(dot,lastDot);dot.hidden=false;
        } else if(history.length===1||status.textContent.startsWith('Face not detected'))prompt();
      });
      samples=[];history=[];prompt();
      while(id===session&&running){
        if(video.readyState>=2)await instance.send({image:video});
        await new Promise(r=>requestAnimationFrame(r));
      }
    } catch(e) {
      if(id===session){stop();document.querySelector('#gaze-status').textContent='Camera or model unavailable. Check permission and network, then retry.';}
    } finally {
      if(instance)try{await instance.close();}catch{}
      if(mesh===instance)mesh=null;
    }
  }
  function take(){
    if(!running||model)return;
    if(history.length<8){status.textContent='Wait for a clear face in the camera, then capture.';return;}
    samples.push({gaze:median(history),target:points[samples.length]});history=[];
    if(samples.length===points.length){
      try{
        const errors=samples.map((s,i)=>{
          const m=fit(samples.filter((_,j)=>i!==j));const p=map(m,s.gaze);
          return (p[0]-s.target[0])**2+(p[1]-s.target[1])**2;
        });
        if(Math.sqrt(errors.reduce((a,b)=>a+b,0)/errors.length)>.24)throw Error('Low calibration quality');
        model=fit(samples);prompt();
      }catch{
        samples=[];prompt();status.textContent='Calibration was unstable. Try again in brighter light.';
      }
    }else prompt();
  }
  document.querySelector('#gaze-start').addEventListener('click',start);
  capture.addEventListener('click',take);panel.querySelector('#gaze-stop').addEventListener('click',stop);
  document.addEventListener('keydown',e=>{
    if(!running)return;
    if(e.key==='Escape'){e.preventDefault();stop();}
    else if(e.code==='Space'&&!model&&document.activeElement!==capture&&document.activeElement!==panel.querySelector('#gaze-stop')){
      e.preventDefault();take();
    }
  });
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&running)stop();});
  window.addEventListener('pagehide',()=>{if(running)stop();});
  window.addEventListener('resize',()=>{if(running&&model){model=null;samples=[];history=[];dot.hidden=true;lastDot=null;prompt();}});
})();
