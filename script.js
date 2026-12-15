export function installScroll(setActive){
 const root=document.documentElement,main=document.querySelector('main');
 const panels=[...document.querySelectorAll('.sheet,#beat-rush')];
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const controller=new AbortController();
 const listen=(el,type,handler)=>el.addEventListener(type,handler,{signal:controller.signal});
 const stops=()=>panels.map(p=>p.getBoundingClientRect().top+scrollY);
 function sync(){
  const index=stops().findLastIndex(top=>top<=scrollY+innerHeight*.42);
  const section=panels[Math.max(0,index)].closest('section');
  setActive(['about','discography','tour'].indexOf(section.id));
 }
 listen(window,'scroll',sync);
 listen(window,'resize',sync);
 if(location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView({behavior:'instant'});
 sync();
 let drag=null,frame=0;
 function follow(){
  if(!drag)return;
  const d=drag.target-scrollY;
  window.scrollTo({top:Math.abs(d)<2||reduced.matches?drag.target:scrollY+d*.26,behavior:'instant'});
  if(Math.abs(d)>1)frame=requestAnimationFrame(follow);
 }
 listen(main,'pointerdown',e=>{
  if(e.pointerType!=='mouse'||e.button!==0||e.target.closest('.noSwiping,button,a,input,textarea,select'))return;
  drag={id:e.pointerId,y:e.clientY,start:scrollY,target:scrollY};
  main.setPointerCapture(e.pointerId);
  root.classList.add('dragging');
  e.preventDefault();
 });
 listen(main,'pointermove',e=>{
  if(drag?.id!==e.pointerId)return;
  drag.target=Math.max(0,Math.min(root.scrollHeight-innerHeight,drag.start+drag.y-e.clientY));
  cancelAnimationFrame(frame);
  follow();
 });
 listen(main,'lostpointercapture',e=>{
  if(drag?.id!==e.pointerId)return;
  const {target,start}=drag;
  drag=null;
  cancelAnimationFrame(frame);
  const points=stops();
  const nearest=y=>points.reduce((a,b)=>Math.abs(a-y)<Math.abs(b-y)?a:b);
  const delta=target-start;
  let dest=target;
  if(Math.abs(delta)>46 && Math.abs(nearest(start)-start)<8){
   const next=delta>0?points.find(p=>p>start+8):points.findLast(p=>p<start-8);
   if(next!=null&&Math.abs(next-start)<innerHeight*1.2&&Math.abs(delta)<innerHeight)dest=next;
  }else if(Math.abs(nearest(target)-target)<innerHeight*.24)dest=nearest(target);
  root.classList.remove('dragging');
  window.scrollTo({top:dest,behavior:reduced.matches?'instant':'smooth'});
 });
 return ()=>{controller.abort();cancelAnimationFrame(frame);root.classList.remove('dragging')};
}


