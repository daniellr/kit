// Claude Wrapped: lee data.json (o data.sample.json) y arma las historias.
// Cada slide define: id, cls, ms, tone, has(d), html(d) y, si anima con JS, tick(el, t, d).
// tick con t = Infinity deja el cuadro final (se usa en Compartir y con movimiento reducido).
(async () => {
  const root = document.documentElement;
  const story = document.getElementById('story');
  const bars = story.querySelector('.bars');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const nf = new Intl.NumberFormat('es-CL', { maximumFractionDigits: 0 });
  const N = n => nf.format(Math.round(Number(n) || 0));
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const tpl = (s, v) => String(s ?? '').replace(/\{(\w+)\}/g, (_, k) => v[k] ?? '');
  const ease = p => 1 - (1 - Math.min(1, Math.max(0, p))) ** 3;
  const day = iso => { const [y, m, d] = iso.split('-').map(Number); return new Date(y, m - 1, d); };
  const longDate = iso => day(iso).toLocaleDateString('es-CL', { day: 'numeric', month: 'long', year: 'numeric' });
  const shortDate = iso => day(iso).toLocaleDateString('es-CL', { day: 'numeric', month: 'long' });
  const hh = h => String(h).padStart(2, '0') + ':00';

  // ---------- datos ----------
  async function load() {
    const forceSample = new URLSearchParams(location.search).has('sample');
    for (const [url, label] of forceSample ? [['data.sample.json', 'sample']] : [['data.json', 'data'], ['data.sample.json', 'sample']]) {
      try {
        const r = await fetch(url, { cache: 'no-store' });
        if (r.ok) return [await r.json(), label];
      } catch (e) { /* sigue con el siguiente */ }
    }
    throw new Error('No encontré data.json ni data.sample.json');
  }
  const [D, source] = await load();
  document.getElementById('src').textContent = source === 'sample' ? 'Datos de ejemplo.' : `Wrapped ${D.year ?? ''}.`;

  // Textos por defecto. Cualquiera se pisa desde data.json → copy.<id>.<campo>.
  const COPY = {
    firstChat: { lab: 'Tu primer chat del año', rem: 'Ahí empezó todo.' },
    time: { lab: 'Tiempo juntos', unitH: 'horas', unitD: 'días', sub: '{hours} horas sumando cada chat', est: 'estimado', rem: 'Más que unas vacaciones.' },
    peak: { lab: 'Tu hora peak', sub: 'A esa hora le escribiste más que a nadie.', rem: '' },
    streak: { lab: 'Tu racha más larga', unit: 'días seguidos', sub: 'Del {from} al {to}.', rem: 'Ni el gimnasio te vio tan seguido.' },
    topDay: { lab: 'El día con más mensajes', unit: 'mensajes', rem: '¿Qué pasó ese día?' },
    catchphrase: { lab: 'Tu muletilla del año', labRank: 'Lo que más le repites', what: 'veces “{word}”', times: '{count} veces', rem0: 'Claude no te devolvió ninguno.', rem: 'Claude te devolvió {claudeCount}.' },
    manners: { lab: 'Educación', gracias: 'gracias', porFavor: 'por favor', perdon: 'perdón', total: 'en {total} mensajes', rem: '¿A tu mamá le dices tantas?', remLow: '{gracias} “gracias”. Poco para lo mucho que trabajamos juntos.' },
    escalation: { lab: 'Cómo fue escalando' },
    patience: {
      lab: 'Veces que le dijiste “de nuevo”, “otra vez” o “así no”', rem: 'La paciencia también se entrena.',
      rotan: ['de nuevo', 'otra vez', 'así no'], banned: 'Y le dejé una lista de {banned} palabras prohibidas.'
    },
    random: { lab: 'Tu pregunta más random', placeholder: 'Escríbele a Claude', rem: 'Y te respondió como si nada.' },
    people: { lab: 'La persona que más nombraste', sub: '{count} menciones', rem: 'Que no se entere.' },
    work: { lab: 'Lo que salió de acá', title: 'Obra', projects: 'proyectos', brandings: 'brandings', fastest: 'el más rápido', slowest: 'el eterno',
      commits: 'commits firmados con Claude Code', commitsOf: 'de {total} commits, firmados con Claude Code ({pct}%)', prs: 'PRs mergeados', named: 'algunos con nombre' },
    type: { lab: 'Te salió', near: 'a un pelo de {name}' },
    claudeLine: { lab: 'Lo que Claude piensa de ti', cite: 'Claude' },
    card: { lab: 'Mi {year} con Claude', sig: '{handle}', credit: 'hecho con el kit de @daniellr' }
  };
  const C = (id, k) => (D.copy?.[id]?.[k] ?? COPY[id][k]);
  const has = v => v !== null && v !== undefined && v !== '' && !(Array.isArray(v) && !v.length);
  const hidden = new Set(D.hidden ?? ['people']);

  // ---------- slides ----------
  const WORK_KEYS = ['commits', 'prs', 'named', 'projects', 'brandings', 'fastest', 'slowest'];
  const DEFS = [
    {
      id: 'firstChat', cls: 's-first', ms: 6000, tone: 'dark',
      has: d => has(d.firstChat?.date) && has(d.firstChat?.message || d.firstChat?.title),
      html: d => {
        const msg = d.firstChat.message || d.firstChat.title;
        return `<p class="lab">${esc(C('firstChat', 'lab'))}</p>
        <div class="mid"><p class="bubble" style="display:block;margin-left:auto;width:fit-content"><span class="typed"></span><span class="rest">${esc(msg)}</span></p>
        <p class="when">${esc(longDate(d.firstChat.date))}</p>${d.firstChat.message && d.firstChat.title ? `<p class="ttl">${esc(d.firstChat.title)}</p>` : ''}</div>
        <p class="rem">${esc(C('firstChat', 'rem'))}</p>`;
      },
      tick(el, t, d) {
        const msg = [...(d.firstChat.message || d.firstChat.title)];
        const dur = Math.min(1100, msg.length * 45);
        const k = Math.round(msg.length * Math.min(1, t / dur));
        el.querySelector('.typed').textContent = msg.slice(0, k).join('');
        el.querySelector('.rest').textContent = msg.slice(k).join('');
      }
    },
    {
      id: 'time', cls: 's-time', ms: 6000, tone: 'dark',
      has: d => has(d.hoursTotal),
      html: d => `<p class="lab">${esc(C('time', 'lab'))}</p>
        <div class="mid"><p class="big num" data-fit="1" data-max="62">0</p>
        <p class="unit">${esc(C('time', 'unitD'))}<span class="est">${esc(C('time', 'est'))}</span></p>
        <p class="sub">${esc(tpl(C('time', 'sub'), { hours: N(d.hoursTotal) }))}</p></div>
        <p class="rem">${esc(C('time', 'rem'))}</p>`,
      tick(el, t, d) {
        const big = el.querySelector('.big'), unit = el.querySelector('.unit'), sub = el.querySelector('.sub');
        const days = d.daysTotal ?? d.hoursTotal / 24;
        const phase = t < 1050 ? 'h' : 'd';
        const txt = phase === 'h' ? N(d.hoursTotal * ease(t / 900)) : N(days);
        if (big.dataset.phase !== phase) {
          big.dataset.phase = phase;
          unit.firstChild.textContent = phase === 'h' ? C('time', 'unitH') : C('time', 'unitD');
          sub.style.visibility = phase === 'h' ? 'hidden' : 'visible';
          setFit(big, phase === 'h' ? N(d.hoursTotal) : N(days));
          if (t !== Infinity && phase === 'd') { big.classList.remove('flip'); void big.offsetWidth; big.classList.add('flip'); }
        }
        big.textContent = txt;
      }
    },
    {
      id: 'peak', cls: 's-peak', ms: 6000, tone: 'dark',
      has: d => has(d.peakHour) && Array.isArray(d.hourHistogram) && d.hourHistogram.length === 24,
      html: d => {
        const max = Math.max(...d.hourHistogram, 1);
        const bars = d.hourHistogram.map((v, h) => `<i class="${h === d.peakHour ? 'pk' : ''}" style="--h:${(v / max).toFixed(3)};animation-delay:${h === d.peakHour ? 0 : h * 18}ms"></i>`).join('');
        const rem = C('peak', 'rem');
        return `<p class="lab">${esc(C('peak', 'lab'))}</p>
        <div class="mid"><p class="big" data-fit=".8">${hh(d.peakHour)}</p><p class="sub">${esc(C('peak', 'sub'))}</p></div>
        <div><div class="chart">${bars}</div><div class="axis"><span>00</span><span>06</span><span>12</span><span>18</span></div></div>
        <p class="rem">${esc(rem)}</p>`;
      }
    },
    {
      id: 'streak', cls: 's-streak', ms: 6500, tone: 'dark',
      has: d => has(d.streak?.days),
      html: d => {
        const y = d.year, act = new Set(d.activeDays ?? []);
        const inStreak = iso => d.streak.from && iso >= d.streak.from && iso <= d.streak.to;
        let months = '';
        for (let m = 0; m < 12; m++) {
          const first = new Date(y, m, 1), len = new Date(y, m + 1, 0).getDate();
          let cells = '<i class="e"></i>'.repeat((first.getDay() + 6) % 7);
          for (let k = 1; k <= len; k++) {
            const iso = `${y}-${String(m + 1).padStart(2, '0')}-${String(k).padStart(2, '0')}`;
            const c = inStreak(iso) ? 'k' : act.has(iso) ? 'a' : '';
            cells += `<i class="${c}" data-d="${iso}"></i>`;
          }
          months += `<div class="mon"><b>${first.toLocaleDateString('es-CL', { month: 'short' }).replace('.', '')}</b><div>${cells}</div></div>`;
        }
        return `<p class="lab">${esc(C('streak', 'lab'))}</p>
        <div class="mid"><p class="big num" data-fit=".42" style="display:inline-block">${N(d.streak.days)}</p>
        <p class="unit">${esc(C('streak', 'unit'))}</p>
        ${d.streak.from ? `<p class="sub">${esc(tpl(C('streak', 'sub'), { from: shortDate(d.streak.from), to: shortDate(d.streak.to) }))}</p>` : ''}
        <div class="cal">${months}</div></div>
        <p class="rem">${esc(C('streak', 'rem'))}</p>`;
      },
      setup(el) {
        // Se prenden en orden cronológico, todos dentro de ~1,2 s
        const lit = [...el.querySelectorAll('.mon i.a, .mon i.k')];
        lit.forEach((c, i) => { c.style.animationDelay = Math.round(i / Math.max(lit.length, 1) * 1100) + 'ms'; });
      }
    },
    {
      id: 'topDay', cls: 's-top', ms: 6000, tone: 'light',
      has: d => has(d.topDay?.date) && has(d.topDay?.messages),
      html: d => `<p class="lab">${esc(C('topDay', 'lab'))}</p>
        <div class="mid"><p class="big" data-fit="1" data-max="40">${esc(shortDate(d.topDay.date))}</p>
        <p class="cnt"><b>${N(d.topDay.messages)}</b><span>${esc(C('topDay', 'unit'))}</span></p></div>
        <p class="rem">${esc(C('topDay', 'rem'))}</p>`,
      tick(el, t, d) { el.querySelector('.cnt b').textContent = N(d.topDay.messages * ease(t / 1000)); }
    },
    {
      id: 'catchphrase', cls: 's-catch', ms: 6500, tone: 'dark',
      has: d => has(d.catchphrase?.word) && d.catchphrase.count > 0,
      html: d => {
        if (Array.isArray(d.catchphrase.ranking) && d.catchphrase.ranking.length) return rankHtml(d);
        const w = d.catchphrase.word;
        const wall = Array.from({ length: 13 }, (_, k) => `<p style="animation-delay:${k * 35}ms">${esc((w + ' ').repeat(6))}</p>`).join('');
        const cc = d.catchphrase.claudeCount;
        const rem = cc ? tpl(C('catchphrase', 'rem'), { claudeCount: N(cc) }) : (cc === 0 ? C('catchphrase', 'rem0') : '');
        return `<div class="wall" aria-hidden="true">${wall}</div>
        <p class="lab">${esc(C('catchphrase', 'lab'))}</p>
        <div class="mid"><p class="big num" data-fit="1" data-max="60">${N(d.catchphrase.count)}</p>
        <p class="what">${esc(tpl(C('catchphrase', 'what'), { word: w }))}</p></div>
        <p class="rem">${esc(rem)}</p>`;
      }
    },
    {
      id: 'manners', cls: 's-manners', ms: 6000, tone: 'dark',
      has: d => d.manners && ['gracias', 'porFavor', 'perdon'].some(k => d.manners[k] > 0),
      html: d => {
        const m = d.manners;
        const rows = ['gracias', 'perdon'].filter(k => has(m[k]))
          .map((k, i) => `<li style="animation-delay:${600 + i * 220}ms"><span class="w">${esc(C('manners', k))}</span><b>${N(m[k])}</b></li>`).join('');
        const tot = m.total;
        const low = tot && (m.gracias || 0) / tot < 0.05;
        const rem = low ? tpl(C('manners', 'remLow'), { gracias: N(m.gracias || 0) }) : C('manners', 'rem');
        return `<p class="lab">${esc(C('manners', 'lab'))}</p>
        <div class="mid pf"><p class="big num" data-fit="1" data-max="44">${N(m.porFavor || 0)}</p><p class="what">“${esc(C('manners', 'porFavor'))}”</p></div>
        <ul class="vs">${rows}</ul>
        ${tot ? `<p class="tot">${esc(tpl(C('manners', 'total'), { total: N(tot) }))}</p>` : ''}
        <p class="rem">${esc(rem)}</p>`;
      }
    },
    {
      id: 'escalation', cls: 's-esc', ms: 6500, tone: 'light',
      has: d => Array.isArray(d.patience?.quotes) && d.patience.quotes.some(q => has(q?.text)),
      html: d => {
        const qs = d.patience.quotes.filter(q => has(q?.text)).slice(0, 4);
        const step = Math.min(420, 1100 / qs.length);
        return `<p class="lab">${esc(C('escalation', 'lab'))}</p>
        <div class="msgs">${qs.map((q, i) => `<div class="msg" style="animation-delay:${Math.round(200 + i * step)}ms">${q.date ? `<p class="dt">${esc(shortDate(q.date))}</p>` : ''}<p class="bub">${esc(q.text)}</p></div>`).join('')}</div>`;
      }
    },
    {
      id: 'patience', cls: 's-pat', ms: 7000, tone: 'light',
      has: d => has(d.patience?.count) && d.patience.count > 0,
      html: d => {
        // Textos desde config/patience.json (vía data.json); si faltan, los de COPY.
        const p = d.patience;
        const pairs = patPairs(d);
        const lab = has(p.label) ? p.label : C('patience', 'lab');
        const ban = has(p.banned) && p.banned > 0 ? p.banned : null;
        const rem = tpl(has(p.remate) ? p.remate : C('patience', 'rem'), { next: N((ban ?? p.count) + 1), count: N(p.count) });
        const fix = pairs[0].length === 2
          ? `<p class="fix"><s class="bad">${esc(pairs[0][0])}</s><span class="good">${esc(pairs[0][1])}</span></p>`
          : `<p class="fix gen"><span class="q">“${esc(pairs[0][0])}”</span></p>`;
        return `<div class="band t"><p class="lab">${esc(lab)}</p></div>
        <div class="band m">${fix}<p class="big num" data-fit="1" data-max="34">${N(d.patience.count)}</p></div>
        <div class="band b">${ban ? `<p class="ban">${esc(tpl(C('patience', 'banned'), { banned: N(ban) }))}</p>` : ''}<p class="rem">${esc(rem)}</p></div>`;
      },
      tick(el, t, d) {
        // Seis cambios en ~1 s; la lista se repite si trae menos de seis y termina en la primera.
        const base = patPairs(d);
        const pairs = Array.from({ length: 6 }, (_, i) => base[i % base.length]);
        pairs[5] = base[0];
        const v = base[0].length === 2;
        const at = [0, 300, 540, 740, 900, 1040];
        const k = t === Infinity ? pairs.length - 1 : at.filter(x => t >= x).length - 1;
        const fix = el.querySelector('.fix');
        if (Number(fix.dataset.k) !== k) {
          fix.dataset.k = k;
          if (v) { fix.querySelector('.bad').textContent = pairs[k][0]; fix.querySelector('.good').textContent = pairs[k][1] ?? ''; }
          else fix.querySelector('.q').textContent = `“${pairs[k][0]}”`;
          fix.classList.remove('go'); void fix.offsetWidth;
          if (t !== Infinity) fix.classList.add('go');
        }
        el.querySelector('.big').textContent = N(d.patience.count * ease(t / 1250));
      }
    },
    {
      id: 'random', cls: 's-rand', ms: 6500, tone: 'dark',
      has: d => has(rqText(d)),
      html: d => {
        const q = rqText(d);
        const date = typeof d.randomQuestion === 'object' ? d.randomQuestion.date : null;
        const typing = Math.min(900, [...q].length * 22);
        return `<p class="lab">${esc(C('random', 'lab'))}</p>
        <div class="sentw" style="--sd:${typing + 150}ms"><p class="sent">${esc(q)}</p>${date ? `<p class="stamp">${esc(shortDate(date))}</p>` : ''}</div>
        <p class="rem">${esc(C('random', 'rem'))}</p>
        <div class="box"><p class="in">${esc(C('random', 'placeholder'))}</p><span class="send" aria-hidden="true"><svg viewBox="0 0 20 20" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M10 16V4M4.5 9.5 10 4l5.5 5.5"/></svg></span></div>`;
      },
      tick(el, t, d) {
        const q = [...rqText(d)];
        const typing = Math.min(900, q.length * 22);
        const inp = el.querySelector('.in');
        if (t < typing + 150) {
          inp.classList.add('typing');
          inp.innerHTML = esc(q.slice(0, Math.round(q.length * Math.min(1, t / typing))).join('')) + '<span class="caret"></span>';
        } else if (inp.classList.contains('typing') || !inp.dataset.done) {
          inp.dataset.done = 1;
          inp.classList.remove('typing');
          inp.textContent = C('random', 'placeholder');
        }
      }
    },
    {
      id: 'people', cls: 's-people', ms: 6000, tone: 'dark',
      has: d => has(d.people) && has(d.people[0]?.name),
      html: d => {
        const top = firstName(d.people[0].name);
        const others = d.people.slice(1, 4).map(p => `<li><b>${esc(firstName(p.name))}</b> · ${N(p.count)}</li>`).join('');
        return `<p class="lab">${esc(C('people', 'lab'))}</p>
        <div class="mid"><div class="flap" data-name="${esc(top)}">${[...top].map(() => '<span></span>').join('')}</div>
        <p class="sub">${esc(tpl(C('people', 'sub'), { count: N(d.people[0].count) }))}</p>
        ${others ? `<ul class="others">${others}</ul>` : ''}</div>
        <p class="rem">${esc(C('people', 'rem'))}</p>`;
      },
      setup(el) {
        const flap = el.querySelector('.flap');
        const n = [...flap.dataset.name].length;
        const size = Math.min(12, (86 - (n - 1)) / n) * 0.62;
        flap.querySelectorAll('span').forEach(s => { s.style.fontSize = size + 'cqw'; s.style.maxWidth = Math.min(12, (86 - (n - 1)) / n) + 'cqw'; });
      },
      tick(el, t, d) {
        // Tablero de aeropuerto: pasan los otros nombres y letras al azar; se fija letra por letra.
        const flap = el.querySelector('.flap');
        const name = [...flap.dataset.name];
        const pool = d.people.map(p => [...firstName(p.name)]);
        const AB = 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZ';
        const step = Math.floor(t / 70);
        flap.querySelectorAll('span').forEach((s, i) => {
          const stop = 600 + i * (500 / Math.max(name.length - 1, 1));
          if (t >= stop) { s.textContent = name[i]; return; }
          const other = pool[(step + i) % pool.length];
          s.textContent = step % 3 === 0 && other[i] ? other[i] : AB[(step * 7 + i * 5) % AB.length];
        });
      }
    },
    {
      id: 'work', cls: 's-work', ms: 7000, tone: 'dark',
      has: d => d.work && WORK_KEYS.some(k => has(d.work[k])),
      html: d => {
        const w = d.work;
        const rows = WORK_KEYS.filter(k => has(w[k])).slice(0, 5).map((k, i) => {
          let v = w[k];
          if (Array.isArray(v)) v = v.join(', ');
          const txt = typeof v === 'string';
          const label = k === 'commits' && w.commitsTotal
            ? tpl(C('work', 'commitsOf'), { total: N(w.commitsTotal), pct: Math.round(w.commits / w.commitsTotal * 100) })
            : C('work', k);
          return `<li style="animation-delay:${i * 160}ms"><b class="${txt ? 'txt' : ''}">${txt ? esc(v) : N(v)}</b><span>${esc(label)}</span></li>`;
        }).join('');
        return `<div class="head"><p class="lab">${esc(C('work', 'lab'))}</p><p class="big" data-fit="1" data-stretch="110%" style="font-stretch:110%">${esc(C('work', 'title'))}</p></div>
        <ul class="stats">${rows}</ul>`;
      }
    },
    {
      id: 'type', cls: 's-type', ms: 6500, tone: 'dark',
      has: d => has(d.type?.name),
      html: d => {
        const words = d.type.name.split(/\s+/);
        return `${d.type.id === 'buho' ? '<span class="moon" aria-hidden="true"></span>' : ''}
        <p class="lab">${esc(C('type', 'lab'))}</p>
        <div class="tyw"><h2 class="type">${words.map(w => `<span data-fit="1" data-max="38" data-group="type" data-stretch="125%">${esc(w)}</span>`).join('')}</h2>
        ${has(d.type.near) ? `<p class="near">${esc(tpl(C('type', 'near'), { name: d.type.near }))}</p>` : ''}</div>
        <div class="foot">${has(d.type.why) ? `<p class="why">${esc(d.type.why)}</p>` : ''}${has(d.type.remate) ? `<p class="rem">${esc(d.type.remate)}</p>` : ''}</div>`;
      }
    },
    {
      id: 'claudeLine', cls: 's-line', ms: 7000, tone: 'light',
      has: d => has(d.claudeLine),
      html: d => {
        const words = d.claudeLine.split(/\s+/);
        const stepMs = Math.min(110, 1050 / Math.max(words.length, 1));
        const qs = Math.max(6, Math.min(10, 10 - (words.length - 12) * 0.13));
        return `<p class="lab">${esc(C('claudeLine', 'lab'))}</p>
        <div class="mid"><blockquote style="font-size:${qs.toFixed(2)}cqw">${words.map((w, i) => `<span style="animation-delay:${Math.round(i * stepMs)}ms">${esc(w)}</span>`).join(' ')}</blockquote>
        <cite style="--cd:${Math.round(words.length * stepMs + 150)}ms">${esc(C('claudeLine', 'cite'))}</cite></div>
        <p class="rem"></p>`;
      }
    },
    {
      id: 'card', cls: 's-card', ms: 9000, tone: 'dark',
      has: d => has(d.card),
      html: d => `<div class="head"><p class="lab">${esc(tpl(C('card', 'lab'), { year: d.year }))}</p>
        ${has(d.type?.name) ? `<p class="big" data-fit="1" data-stretch="110%" style="font-stretch:110%">${esc(d.type.name)}</p>` : ''}</div>
        <ul class="stats" style="--vs:${Math.min(10, 30 / (Math.max(...d.card.slice(0, 4).map(c => String(c.value).length)) * 0.62)).toFixed(2)}cqw">${d.card.slice(0, 4).map(c => `<li><b>${esc(c.value)}</b><span>${esc(c.label)}</span></li>`).join('')}</ul>
        ${has(d.claudeLine) ? `<blockquote style="font-size:${Math.max(3.8, Math.min(5.2, 5.2 - (d.claudeLine.split(/\s+/).length - 14) * 0.05)).toFixed(2)}cqw">“${esc(d.claudeLine)}”<cite>${esc(C('claudeLine', 'cite'))}</cite></blockquote>` : '<span></span>'}
        <div class="sig">${has(d.handle) ? `<p class="who">${esc(tpl(C('card', 'sig'), { handle: d.handle }))}</p>` : ''}<p class="credit">${esc(C('card', 'credit'))}</p></div>`
    }
  ];
  // Ranking de muletillas: las filas entran de la última a la primera; la 1 queda gigante.
  function rankHtml(d) {
    const rk = d.catchphrase.ranking;
    const n = rk.length;
    const rows = rk.slice(1).map((x, i) => {
      const pos = i + 2;
      return `<li style="animation-delay:${(n - pos) * 190}ms"><i>${pos}</i><span>${esc(x.text)}</span><b>${N(x.count)}</b></li>`;
    }).join('');
    const d1 = (n - 1) * 190 + 80;
    return `<p class="lab">${esc(C('catchphrase', 'labRank'))}</p>
      <div class="mid rank1" style="--d1:${d1}ms"><p class="pos">1</p><p class="big" data-fit=".9" data-max="40">${esc(rk[0].text)}</p>
      <p class="what">${esc(tpl(C('catchphrase', 'times'), { count: N(rk[0].count) }))}</p></div>
      <ol class="rank">${rows}</ol>
      <p class="rem" style="--d2:${d1 + 380}ms">${esc(d.catchphrase.remate ?? '')}</p>`;
  }
  // Palabras de la animación de paciencia: pares [mala, buena] o palabras sueltas [palabra].
  function patPairs(d) {
    const p = d.patience;
    if (Array.isArray(p.pairs) && p.pairs.some(x => Array.isArray(x) && x.length === 2)) return p.pairs.filter(x => Array.isArray(x) && x.length === 2);
    const words = [p.rotan, Object.keys(p.detail ?? {}), C('patience', 'rotan')].find(x => Array.isArray(x) && x.some(has));
    return words.filter(has).map(w => [w]);
  }
  function rqText(d) {
    const r = d.randomQuestion;
    return r && typeof r === 'object' ? r.text : r;
  }
  function firstName(s) { return String(s).trim().split(/\s+/)[0]; }

  const defs = DEFS.filter(s => !hidden.has(s.id) && s.has(D));
  function build(def) {
    const el = document.createElement('section');
    el.className = `slide ${def.cls}`;
    el.dataset.id = def.id;
    el.innerHTML = def.html(D);
    def.setup?.(el);
    return el;
  }
  const slides = defs.map(def => { const el = build(def); story.appendChild(el); return el; });
  bars.innerHTML = slides.map(() => '<i><b></b></i>').join('');
  const fills = [...bars.querySelectorAll('b')];

  // ---------- ajuste de letra al ancho ----------
  const meas = document.createElement('span');
  meas.style.cssText = 'position:absolute;left:-9999px;top:0;visibility:hidden;white-space:nowrap;font-size:100px;font-weight:900;letter-spacing:-.02em';
  document.body.appendChild(meas);
  let fitW = 0;
  function sizeFor(text, stretch, ratio, W, el) {
    meas.style.fontFamily = getComputedStyle(root).getPropertyValue('--disp');
    if (el) { const cs = getComputedStyle(el); meas.style.fontVariantNumeric = cs.fontVariantNumeric; meas.style.fontWeight = cs.fontWeight; }
    meas.style.fontStretch = stretch || '100%';
    meas.textContent = text;
    const w = meas.getBoundingClientRect().width || 1;
    return (100 * W * ratio / w).toFixed(1) + 'px';
  }
  // data-fit: fracción del ancho útil; data-max: tope en cqw; data-group: comparten el tamaño menor.
  function setFit(el, text) {
    const host = el.closest('.story');
    const SW = host?.clientWidth || fitW;
    if (!SW) return;
    let px = parseFloat(sizeFor(text ?? el.textContent, el.dataset.stretch, Number(el.dataset.fit), SW * 0.86, el));
    if (el.dataset.max) px = Math.min(px, SW * Number(el.dataset.max) / 100);
    el.style.fontSize = px.toFixed(1) + 'px';
  }
  function fitScope(scope) {
    for (const el of scope.querySelectorAll('[data-fit]')) {
      if (el.closest('.s-time')) continue; // lo maneja su tick
      setFit(el);
    }
    const groups = {};
    for (const el of scope.querySelectorAll('[data-group]')) (groups[el.dataset.group] ??= []).push(el);
    for (const els of Object.values(groups)) {
      const m = Math.min(...els.map(e => parseFloat(e.style.fontSize)));
      els.forEach(e => { e.style.fontSize = m + 'px'; });
    }
  }
  function fit(scope = story) {
    fitW = story.clientWidth;
    fitScope(scope);
    const s = slides[cur];
    if (s?.classList.contains('s-time')) { const b = s.querySelector('.big'); delete b.dataset.phase; defs[cur].tick(s, reduce ? Infinity : elapsed, D); }
  }

  // ---------- reproductor ----------
  let cur = 0, elapsed = 0, last = performance.now(), paused = false;
  function show(n) {
    if (n < 0) n = 0;
    if (n >= slides.length) n = 0;
    slides[cur]?.classList.remove('on');
    cur = n;
    elapsed = 0;
    const s = slides[cur];
    s.classList.remove('on');
    s.querySelectorAll('[data-phase],[data-k],[data-done]').forEach(e => { delete e.dataset.phase; delete e.dataset.k; delete e.dataset.done; });
    void s.offsetWidth;
    s.classList.add('on');
    story.classList.toggle('lt', defs[cur].tone === 'light');
    fills.forEach((f, j) => { f.style.width = j < cur ? '100%' : '0%'; });
    defs[cur].tick?.(s, reduce ? Infinity : 0, D);
  }
  function setPause(v) { paused = v; story.classList.toggle('paused', v); }
  function loop(now) {
    const dt = Math.min(100, now - last);
    last = now;
    if (!paused) elapsed += dt;
    const def = defs[cur];
    fills[cur].style.width = Math.min(100, elapsed / def.ms * 100) + '%';
    if (def.tick && !reduce && elapsed < 2000) def.tick(slides[cur], elapsed, D);
    if (!paused && elapsed >= def.ms && cur < slides.length - 1) show(cur + 1);
    requestAnimationFrame(loop);
  }

  let holdT = 0, held = false, down = false;
  story.addEventListener('pointerdown', () => {
    down = true; held = false;
    clearTimeout(holdT);
    holdT = setTimeout(() => { held = true; setPause(true); }, 220);
  });
  story.addEventListener('pointerup', e => {
    if (!down) return;
    down = false;
    clearTimeout(holdT);
    if (held) { setPause(false); return; }
    const r = story.getBoundingClientRect();
    show(e.clientX - r.left < r.width * 0.3 ? cur - 1 : cur + 1);
  });
  story.addEventListener('pointercancel', () => { down = false; clearTimeout(holdT); if (held) setPause(false); });
  story.addEventListener('contextmenu', e => e.preventDefault());
  document.addEventListener('keydown', e => {
    if (e.target.closest?.('button')) return;
    if (e.key === 'ArrowRight') show(cur + 1);
    else if (e.key === 'ArrowLeft') show(cur - 1);
    else if (e.key === ' ') { e.preventDefault(); setPause(!paused); }
  });
  document.addEventListener('visibilitychange', () => setPause(document.hidden));


  // ---------- Compartir: PNG 1080×1920 del cuadro final ----------
  let fontCSS = null;
  async function render(i) {
    const def = defs[i];
    const box = document.createElement('div');
    box.className = 'story exp' + (def.tone === 'light' ? ' lt' : '');
    const el = build(def);
    el.classList.add('on', 'still');
    box.appendChild(el);
    document.body.appendChild(box);
    try {
      def.tick?.(el, Infinity, D);
      if (def.id === 'time') el.querySelectorAll('[data-fit]').forEach(f => setFit(f, f.textContent));
      else fitScope(el);
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      fontCSS ??= await htmlToImage.getFontEmbedCSS(box);
      return await htmlToImage.toBlob(box, {
        width: 540, height: 960, canvasWidth: 1080, canvasHeight: 1920, pixelRatio: 1,
        fontEmbedCSS: fontCSS, style: { position: 'static', left: '0', top: '0' }
      });
    } finally { box.remove(); }
  }
  const shareBtn = document.getElementById('share');
  shareBtn.addEventListener('click', async () => {
    const i = cur;
    shareBtn.disabled = true;
    const label = shareBtn.textContent;
    shareBtn.textContent = 'Generando…';
    try {
      const blob = await render(i);
      const name = `claude-wrapped-${String(i + 1).padStart(2, '0')}-${defs[i].id}.png`;
      const file = new File([blob], name, { type: 'image/png' });
      if (matchMedia('(pointer:coarse)').matches && navigator.canShare?.({ files: [file] })) {
        await navigator.share({ files: [file] }).catch(() => {});
      } else {
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = name;
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
      }
    } catch (e) {
      console.error(e);
      alert('No pude generar la imagen.');
    } finally {
      shareBtn.disabled = false;
      shareBtn.textContent = label;
    }
  });
  window.__wrapped = { render, show, defs, slides };

  const ro = new ResizeObserver(() => fit());
  ro.observe(story);
  if (document.fonts) {
    document.fonts.load('900 100px "TikTok Sans"').then(() => fit(), () => fit());
    document.fonts.addEventListener('loadingdone', () => fit());
  }
  const start = Number(new URLSearchParams(location.search).get('s'));
  fit();
  show(Number.isFinite(start) && start > 0 ? Math.min(start - 1, slides.length - 1) : 0);
  requestAnimationFrame(loop);
})();
