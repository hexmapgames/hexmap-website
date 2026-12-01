  // ---- screenshot lightbox ----
  const shots=[...document.querySelectorAll('.shot')];
  const lb=document.getElementById('lightbox');
  const lbImg=document.getElementById('lbImg');
  const lbCap=document.getElementById('lbCap');
  let idx=0;

  function show(i){
    idx=(i+shots.length)%shots.length;
    const s=shots[idx];
    lbImg.src=s.dataset.full;
    lbImg.alt=s.dataset.cap;
    lbCap.textContent=s.dataset.cap.replace(/&amp;/g,'&');
  }
  function openLb(i){ show(i); lb.classList.add('open'); document.body.style.overflow='hidden'; }
  function closeLb(){ lb.classList.remove('open'); document.body.style.overflow=''; }

  shots.forEach((s,i)=>s.addEventListener('click',()=>openLb(i)));
  document.getElementById('lbClose').addEventListener('click',closeLb);
  document.getElementById('lbPrev').addEventListener('click',e=>{e.stopPropagation();show(idx-1);});
  document.getElementById('lbNext').addEventListener('click',e=>{e.stopPropagation();show(idx+1);});
  lb.addEventListener('click',e=>{ if(e.target===lb) closeLb(); });
  document.addEventListener('keydown',e=>{
    if(!lb.classList.contains('open')) return;
    if(e.key==='Escape') closeLb();
    if(e.key==='ArrowLeft') show(idx-1);
    if(e.key==='ArrowRight') show(idx+1);
  });
