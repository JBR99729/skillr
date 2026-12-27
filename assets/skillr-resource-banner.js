(() => {
  'use strict';
  const script = document.currentScript;
  const assetRoot = new URL('.', script?.src || location.href);
  const base = new URL('skillr-resource-banner/', assetRoot);
  const appHost = location.hostname === 'app.skillrhub.com' || /skillr-app.*workers\.dev$/.test(location.hostname);
  const store = 'https://www.teacherspayteachers.com/store/skillrhub';
  const practice = 'https://app.skillrhub.com/?try=1';
  const id = 'skillr-resource-banner';
  if (window.skillrResourceBannerLoaded) return;
  window.skillrResourceBannerLoaded = true;
  // Do not add a promotional carousel to an assessment, a fullscreen lesson,
  // an authentication, administrative, billing or private learner route.
  if (/^\/(?:quiz|practice|assessment-tasks|teacher-slides|student|admin|admin-app|account|school|tutor|distributor|billing|pdf-exercise|dashboard)(?:\/|$)/i.test(location.pathname)
      || /(?:password-reset|offline|classroom-slides|404)\.html$/i.test(location.pathname)) return;
  if (appHost && !['/', '/index.html', '/learning/', '/learning/index.html'].includes(location.pathname)) return;
  if (appHost && [...new URLSearchParams(location.search).keys()].some(k=>['assessment','skill','qa','qa_review','qa_preview','qa_session'].includes(k))) return;
  const contents = [
    {theme:'blue',label:'SkillrHub on Teachers Pay Teachers',title:'Teach with confidence.',text:'Ready-to-teach slides, matching worksheets and assessments. Explore Australian and US curriculum resources.',cta:'Browse the TpT store',href:store,visual:'<div class="srb-card"><span>Real teaching resource preview</span><img src="'+new URL('fractions.webp',base).href+'" alt="Fraction cards on a common number line" width="230" height="61" decoding="async"><small>Slides · Worksheets · Assessments</small></div>'},
    {theme:'purple',label:'Printable resources',title:'Teach. Practise. Assess.',text:'Find free samples and optional paid worksheet packs for lessons, homework and homeschooling.',cta:'Explore our TpT resources',href:store,visual:'<div class="srb-card"><span>Real worksheet preview</span><img src="'+new URL('counting.webp',base).href+'" alt="Worked example counting from 98 past 100" width="230" height="58" decoding="async"><img src="'+new URL('counters.webp',base).href+'" alt="Count the shapes worksheet preview" width="230" height="57" decoding="async"><small>Learn step by step</small></div>'},
    {theme:'green',label:'SkillrHub digital practice',title:'Little steps. Real progress.',text:'Try online questions with feedback. Sign in free to save progress and access matching topic assessments where available.',cta:'Try free digital practice',href:practice,visual:'<div class="srb-card srb-practice" aria-label="Illustrative example question: Which equals one half? Two fourths is correct."><span>Example question · 2 of 5</span><div class="srb-progress"><i></i></div><strong>Which equals ½?</strong><div class="srb-answers" aria-hidden="true"><b>¼</b><b class="srb-correct">2/4 ✓</b><b>¾</b><b>⅓</b></div><small>Correct! 2 out of 4 = one half.</small></div>'}
  ];
  let root = null, timer = null, index = 0, hovered = false, focused = false;
  let paused = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches || false;
  function dispose(){clearInterval(timer);timer=null;if(root?.isConnected) root.remove();root=null;}
  function mount(anchor, inside, dashboardButton) {
    if (!anchor?.isConnected || document.getElementById(id)) return;
    const el = document.createElement('aside');
    el.id=id;el.setAttribute('aria-label','Featured SkillrHub learning resources');el.setAttribute('aria-roledescription','carousel');
    el.innerHTML='<div class="srb-panels">'+contents.map((c,i)=>'<article class="srb-panel srb-'+c.theme+'" aria-label="'+(i+1)+' of 3" '+(i?'hidden':'')+'><div class="srb-copy"><span class="srb-label">'+c.label+'</span><h2>'+c.title+'</h2><p>'+c.text+'</p><a class="srb-cta" href="'+c.href+'" target="_blank" rel="noopener noreferrer">'+c.cta+'</a></div><div class="srb-visual" aria-hidden="false"><div class="srb-stack"></div><div class="srb-stack srb-stack2"></div>'+c.visual+'</div></article>').join('')+'</div><div class="srb-toolbar"><div class="srb-controls"><button type="button" data-srb-action="previous" aria-label="Previous slide">‹</button><button type="button" data-srb-action="pause" aria-label="Pause rotation">Ⅱ</button><button type="button" data-srb-action="next" aria-label="Next slide">›</button></div><div class="srb-dots" role="group" aria-label="Select featured resource">'+contents.map((c,i)=>'<button type="button" data-srb-index="'+i+'" aria-label="'+c.label+'" aria-current="'+(i===0?'true':'false')+'"></button>').join('')+'</div><span class="srb-count">1 / 3</span></div>';
    root=el;index=appHost?2:0;hovered=false;focused=false;
    el.hidden=true;
    const styleId='skillr-resource-banner-styles';
    let styles=document.getElementById(styleId);
    if(!styles){styles=document.createElement('link');styles.id=styleId;styles.rel='stylesheet';styles.href=new URL('skillr-resource-banner.css?v=20261227-2',assetRoot).href;styles.addEventListener('load',()=>{styles.dataset.ready='1';},{once:true});document.head.append(styles);}
    if (inside) anchor.append(el); else anchor.after(el);
    if(styles.dataset.ready==='1'||styles.sheet){el.hidden=false;}else{styles.addEventListener('load',()=>{el.hidden=false;},{once:true});styles.addEventListener('error',()=>{if(root===el)dispose();},{once:true});}
    const panels=Array.from(el.querySelectorAll('.srb-panel')),dots=Array.from(el.querySelectorAll('[data-srb-index]')),pause=el.querySelector('[data-srb-action="pause"]');
    if(dashboardButton) {
      // Use the app's existing catalogue action, not a new route or guest session.
      const cta=panels[2].querySelector('.srb-cta');
      cta.removeAttribute('target');cta.href='#app';
      cta.addEventListener('click',event=>{const button=document.querySelector('#app [data-view="catalogue"]');if(button){event.preventDefault();button.click();}});
    }
    function render(next){
      index=(next+panels.length)%panels.length;
      panels.forEach((panel,i)=>{panel.hidden=i!==index;panel.toggleAttribute('inert',i!==index);});
      dots.forEach((dot,i)=>dot.setAttribute('aria-current',String(i===index)));
      el.querySelector('.srb-count').textContent=(index+1)+' / '+panels.length;
    }
    function refresh(){
      clearInterval(timer);timer=null;
      pause.textContent=paused?'▶':'Ⅱ';pause.setAttribute('aria-label',paused?'Resume rotation':'Pause rotation');pause.title=paused?'Resume rotation':'Pause rotation';
      if(!paused&&!hovered&&!focused&&!document.hidden&&el.isConnected)timer=setInterval(()=>{if(!el.isConnected){clearInterval(timer);timer=null;return;}render(index+1);},6000);
    }
    el.querySelector('[data-srb-action="previous"]').addEventListener('click',()=>{render(index-1);refresh();});
    el.querySelector('[data-srb-action="next"]').addEventListener('click',()=>{render(index+1);refresh();});
    pause.addEventListener('click',()=>{paused=!paused;refresh();});
    dots.forEach((dot,i)=>dot.addEventListener('click',()=>{render(i);refresh();}));
    el.addEventListener('pointerenter',()=>{hovered=true;refresh();});el.addEventListener('pointerleave',()=>{hovered=false;refresh();});
    el.addEventListener('focusin',()=>{focused=true;refresh();});el.addEventListener('focusout',event=>{if(!el.contains(event.relatedTarget)){focused=false;refresh();}});
    el.addEventListener('keydown',event=>{if(event.key==='ArrowLeft'||event.key==='ArrowRight'){event.preventDefault();render(index+(event.key==='ArrowLeft'?-1:1));refresh();}});
    const onVisibility=()=>{if(el.isConnected)refresh();else document.removeEventListener('visibilitychange',onVisibility);};
    document.addEventListener('visibilitychange',onVisibility);
    render(index);refresh();
  }
  function publicPage(){
    // The primary search and exact skill CTAs stay first. Product details and
    // authored teaching content are unchanged; no banner overlaps anything.
    const main=document.querySelector('main, [role="main"], article');
    if(!main){const footer=document.querySelector('footer');if(footer?.parentNode){if(footer.previousElementSibling)mount(footer.previousElementSibling,false,false);else mount(document.body,true,false);}else if(document.body)mount(document.body,true,false);return;}
    const anchor=main.querySelector('#topic-search,.shortcuts,.rl-intro,.portal-hero,[aria-label="Product details"],article > .hm-hero,article > .page-hero,.page-hero');
    if(anchor)mount(anchor,false,false);else mount(main,true,false);
  }
  function appPage(){
    const discovery=document.querySelector('#skillr-parent-home .sh-hero');
    if(discovery){if(!root?.isConnected)mount(discovery,false,false);return;}
    // Signed-in dashboard only. Do not mount on profile, auth, question, test,
    // loading, code-picker or administrative views. The portal replaces its
    // subtree on navigation, so the banner goes away with the dashboard.
    const dashboard=document.querySelector('#app .free-learning-dashboard, #app .learner-dashboard-v2');
    const action=document.querySelector('#app [data-view="catalogue"]');
    if(!dashboard||!action){if(root)dispose();return;}
    if(!root?.isConnected)mount(dashboard,false,true);
  }
  function start(){
    if(!appHost){publicPage();return;}
    appPage();
    const host=document.getElementById('app');
    if(host&&typeof MutationObserver==='function'){
      let pending=false;
      new MutationObserver(()=>{if(pending)return;pending=true;queueMicrotask(()=>{pending=false;appPage();});}).observe(host,{childList:true,subtree:true});
    }
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
