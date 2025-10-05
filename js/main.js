const API_BASE =
  (location.hostname === 'localhost' || location.hostname === '127.0.0.1')
    ? 'http://127.0.0.1:5000'   // dev: Flask on 5000
    : '';                       // prod: same origin /predict

// ...then inside postPredict():
async function postPredict(payload){
  const url = `${API_BASE}/predict`;
  try {
    const res = await fetch(url, payload instanceof FormData ? {
      method: 'POST',
      body: payload,
      // mode: 'cors'  // optional; CORS(app) is already set server-side
    } : {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify(payload),
      // mode: 'cors'
    });
    return await res.json();
  } catch (err) {
    return { status: 'error', message: `Network error: ${String(err)}` };
  }
}

// === Robot overlay (Three.js) ===
(function(){
  const ROBOT_PATHS = [
    'assets/models/robot_model.obj', // preferred
    'robot_model.obj'                // fallback if you keep it at project root
  ];

  const visibleOn = new Set([
    'landing-page',      // has Begin button
    'main-menu-page',    // has buttons
    'test-data-page',    // has Analyze/Test buttons
    'credits-page'       // end page
  ]);

  const mount = document.getElementById('robot-overlay');
  if (!mount) return;

  let renderer, scene, camera, light, robot, frameId;
  let t0 = performance.now();

  function initRenderer(){
    renderer = new THREE.WebGLRenderer({ antialias:true, alpha:true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    renderer.outputEncoding = THREE.sRGBEncoding;
    mount.innerHTML = '';
    mount.appendChild(renderer.domElement);
  }

  function initScene(){
    scene = new THREE.Scene();
    camera = new THREE.PerspectiveCamera(30, mount.clientWidth / mount.clientHeight, 0.1, 100);
    camera.position.set(0, 0.2, 3.6);

    light = new THREE.DirectionalLight(0xffffff, 1.0);
    light.position.set(2, 3, 5);
    scene.add(light);
    scene.add(new THREE.AmbientLight(0x88aaff, 0.6));
  }

  function loadRobot(){
    return new Promise((resolve) => {
      const loader = new THREE.OBJLoader();
      function tryLoad(i){
        if (i >= ROBOT_PATHS.length) { resolve(null); return; }
        loader.load(
          ROBOT_PATHS[i],
          (obj)=>{
            // normalize size a bit
            obj.traverse(n=>{
              if (n.isMesh) {
                n.castShadow = false; n.receiveShadow = false;
                if (!n.material) return;
                n.material.transparent = true;
                n.material.opacity = 0.98;
              }
            });
            // scale + orient
            obj.scale.set(0.9, 0.9, 0.9);
            obj.rotation.set(0, Math.PI * 0.15, 0);
            robot = obj;
            scene.add(robot);
            resolve(robot);
          },
          undefined,
          ()=>tryLoad(i+1)
        );
      }
      tryLoad(0);
    });
  }

  function onResize(){
    if (!renderer || !camera) return;
    const w = mount.clientWidth, h = mount.clientHeight;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  window.addEventListener('resize', onResize);

  function animate(){
    frameId = requestAnimationFrame(animate);
    const t = (performance.now() - t0) * 0.001;
    if (robot){
      // gentle hover + slow spin
      robot.position.y = Math.sin(t * 2.0) * 0.06;
      robot.rotation.y += 0.01;
    }
    renderer.render(scene, camera);
  }

  async function boot(){
    initRenderer();
    initScene();
    await loadRobot();
    onResize();
    animate();
    updateRobotVisibility(); // initial
  }

  // Call this whenever the page changes
  window.updateRobotVisibility = function(){
    const active = document.querySelector('.page.active');
    if (!active) return;
    const id = active.id;
    const shouldShow = visibleOn.has(id);
    mount.style.display = shouldShow ? 'block' : 'none';
  };

  boot();
})();


function alignSubtitlePairs(context=document){
  const titles=context.querySelectorAll('.hero-title');
  titles.forEach(title=>{
    const wrap=title.parentElement; const sub=wrap?wrap.querySelector('.hero-subtitle'):null;
    if(!sub) return;
    sub.style.width='auto';
    const w=Math.ceil(title.getBoundingClientRect().width);
    sub.style.width=w+'px';
  });
}
function showPage(id){document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));document.getElementById(id)?.classList.add('active');}

// Make showPage also toggle the robot visibility
if (typeof showPage === 'function') {
  const _showPage = showPage;
  window.showPage = function(id){
    _showPage(id);
    if (typeof updateRobotVisibility === 'function') {
      updateRobotVisibility();
    }
  };
}

document.addEventListener('DOMContentLoaded',()=>{
  alignSubtitlePairs(); window.addEventListener('resize',()=>alignSubtitlePairs());
  if(document.fonts && document.fonts.ready){ document.fonts.ready.then(()=>alignSubtitlePairs()); }

  const beginBtn=document.getElementById('begin-journey-btn');
  const introVideo=document.getElementById('intro-video');
  const skipIntro=document.getElementById('skip-intro');

  if(beginBtn){
    beginBtn.addEventListener('click', async()=>{
      showPage('intro-video-page'); alignSubtitlePairs(document.getElementById('intro-video-page'));
      try{ introVideo.currentTime=0; introVideo.muted=false; await introVideo.play(); }
      catch(e){ try{ introVideo.muted=true; await introVideo.play(); } catch(e2){} }
    });
  }
  if(skipIntro){ skipIntro.addEventListener('click', ()=>{ introVideo.pause(); introVideo.currentTime=0; showPage('main-menu-page'); alignSubtitlePairs(document.getElementById('main-menu-page')); }); }
  if(introVideo){ introVideo.addEventListener('ended', ()=>{ showPage('main-menu-page'); alignSubtitlePairs(document.getElementById('main-menu-page')); }); }

  const seeTraining=document.getElementById('see-training-btn');
  const trainingVideo=document.getElementById('training-video');
  const backFromTraining=document.getElementById('back-from-training');
  const testDataBtn=document.getElementById('test-data-btn');

  if(seeTraining && trainingVideo){
    seeTraining.addEventListener('click', async()=>{
      showPage('training-page'); alignSubtitlePairs(document.getElementById('training-page'));
      try{ trainingVideo.currentTime=0; trainingVideo.muted=false; await trainingVideo.play(); }
      catch(e){ try{ trainingVideo.muted=true; await trainingVideo.play(); } catch(e2){} }
    });
  }
  if(backFromTraining){ backFromTraining.addEventListener('click', ()=>{ trainingVideo.pause(); trainingVideo.currentTime=0; showPage('main-menu-page'); alignSubtitlePairs(document.getElementById('main-menu-page')); }); }
  if(trainingVideo){ trainingVideo.addEventListener('ended', ()=>{ showPage('main-menu-page'); alignSubtitlePairs(document.getElementById('main-menu-page')); }); }

  if(testDataBtn){ testDataBtn.addEventListener('click', ()=>{ showPage('test-data-page'); alignSubtitlePairs(document.getElementById('test-data-page')); }); }

  // Test data flow
  const analyzeBtn=document.getElementById('analyze-btn');
  const fileInput=document.getElementById('file-input');
  const textInput=document.getElementById('text-input');
  const uploadMsg = document.getElementById('upload-status-msg');
  const loading=document.getElementById('loading-animation');
  const inputSection=document.getElementById('input-section');
  const resultsSection=document.getElementById('results-section');
  const resultsContent=document.getElementById('results-content');
  const testAnother=document.getElementById('test-another-btn');
  const endJourney=document.getElementById('end-journey-btn');

  async function postPredict(payload){
    const url='http://localhost:5000/predict';
    try{
      const res = await fetch(url, payload instanceof FormData ? { method:'POST', body:payload } : { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload) });
      return await res.json();
    }catch(err){ return {status:'error', message:String(err)}; }
  }

  if(analyzeBtn){
    analyzeBtn.addEventListener('click', async()=>{
      loading.classList.remove('hidden'); inputSection.classList.add('hidden'); resultsSection.classList.remove('active'); resultsContent.textContent='';
      await new Promise(r=>setTimeout(r,600));
      let resp;
      if(fileInput.files && fileInput.files.length){
        const form=new FormData(); form.append('file', fileInput.files[0]); resp=await postPredict(form);
      } else if(textInput.value.trim()){
        try{ const parsed=JSON.parse(textInput.value.trim()); resp=await postPredict({json:parsed}); }
        catch(e){ resp={status:'error', message:'Invalid JSON in text area.'}; }
      } else {
        resp={status:'error', message:'Please upload a file or paste JSON first.'};
      }
      if (fileInput && uploadMsg){
        fileInput.addEventListener('change', () => {
          uploadMsg.classList.remove('ok','err');
          if (fileInput.files && fileInput.files.length){
            const f = fileInput.files[0];
            uploadMsg.textContent = `File selected: ${f.name}`;
            uploadMsg.classList.add('ok');
            uploadMsg.classList.remove('hidden');
          } else {
            uploadMsg.textContent = `No file selected`;
            uploadMsg.classList.add('err');
            uploadMsg.classList.remove('hidden');
          }
        });
      }      
      loading.classList.add('hidden'); resultsSection.classList.add('active'); inputSection.classList.remove('hidden'); resultsContent.textContent=JSON.stringify(resp,null,2);
    });
  }
  if(testAnother){ testAnother.addEventListener('click', ()=>{ resultsSection.classList.remove('active'); resultsContent.textContent=''; fileInput.value=''; textInput.value=''; }); }
  if(endJourney){ endJourney.addEventListener('click', ()=>{ showPage('credits-page'); }); }

  // shooting stars
  const cont=document.querySelector('.shooting-stars');
  if(cont){
    for(let i=0;i<12;i++){ const s=document.createElement('div'); s.className='shooting-star'; s.style.top=(Math.random()*100)+'vh'; s.style.left=(Math.random()*-100 - 20)+'px'; s.style.animationDelay=(Math.random()*5)+'s'; s.style.animationDuration=(1.6+Math.random()*1.2)+'s'; cont.appendChild(s); }
  }
});
