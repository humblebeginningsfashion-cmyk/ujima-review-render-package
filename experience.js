(() => {
  const guide = document.querySelector('#guide');
  if (guide) {
    const welcome = document.createElement('aside');
    welcome.className = 'guide-welcome';
    document.body.append(welcome);
    function draw(compact = false) {
      const es = document.querySelector('#language')?.value === 'es';
      const t = (en, spanish) => es ? spanish : en;
      welcome.replaceChildren();
      welcome.setAttribute('aria-label', t('Ujima care guide','Guía de atención de Ujima'));
      function button(label, action) {
        const b = document.createElement('button');
        b.type = 'button'; b.textContent = label; b.onclick = action; welcome.append(b);
      }
      if (compact) { button(t('Open care guide','Abrir guía'), () => draw(false)); return; }
      const heading = document.createElement('strong');
      heading.textContent = t('How can we help today?','¿Cómo podemos ayudarle hoy?');
      const text = document.createElement('p');
      text.textContent = t('I’m Ujima’s care guide. I can explain services, help you ask about Medicaid or guide you to a practice appointment.','Soy la guía de Ujima. Puedo explicar los servicios, orientarle sobre Medicaid o guiarle a una cita de práctica.');
      welcome.append(heading,text);
      button(t('Explore with the guide','Explorar con la guía'), () => {
        draw(true); guide.open = true; guide.scrollIntoView({block:'center'}); guide.querySelector('#question')?.focus({preventScroll:true});
      });
      button(t('Minimize','Minimizar'), () => draw(true));
    }
    draw();
    document.querySelector('#language')?.addEventListener('change', () => draw());
    document.querySelector('#visitor-guide')?.addEventListener('click', () => {draw(true);guide.open=true});
    guide.addEventListener('focusin',()=>draw(true));
    return;
  }
  const main = document.querySelector('main');
  const notes = main && Array.from(main.children).find(el=>el.querySelector('h2')?.textContent==='My session notes');
  const firstSection = main?.querySelector('section');
  if(notes && firstSection && notes!==firstSection)firstSection.before(notes);
  if (!main || !Array.from(main.querySelectorAll('h2')).some(h=>h.textContent==='Team access')) return;
  const groups = {
    'Visits and clinical notes':['Appointment calendar'],
    'Staff messages':['Workspace announcements','Call and meeting notes'],
    'Team and assignments':['Team access','Assign work','Work queue','Service register'],
    'Time and payments':['Worker rates','Log my work','Time and payout books','Rodney’s proposed 25% report'],
    'Contacts and privacy':['My organization leads','Workspace privacy','Restricted client directory'],
    'Activity history':['Activity report']
  };
  const sections=Array.from(main.children).filter(e=>e.tagName==='SECTION');
  const first=sections[0]; if(!first)return;
  const nav=document.createElement('nav');nav.className='admin-categories';nav.setAttribute('aria-label','Administrator sections');first.before(nav);
  const history=main.querySelector('a[href$="/audit"]')?.parentElement;
  const names=Object.keys(groups);
  const buttons=names.map(name=>{const b=document.createElement('button');b.type='button';b.textContent=name;b.onclick=()=>show(name);nav.append(b);return b});
  function show(name){
    sections.forEach(el=>{const title=el.querySelector('h2')?.textContent;el.hidden=!groups[name].includes(title)&&Object.values(groups).flat().includes(title)});
    if(history)history.hidden=name!=='Activity history';
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.textContent===name)));
    sessionStorage.setItem('ujima-admin-section',name);
  }
  const saved=sessionStorage.getItem('ujima-admin-section');show(names.includes(saved)?saved:names[0]);
})();
