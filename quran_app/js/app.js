/* ============================================================================
   نُور — منظومة المصحف الذكية
   محرّك التطبيق: عرض سور/آيات + صور الآيات + تلاوة متزامنة + فيديو لكل آية
   ========================================================================== */
'use strict';

const D = window.QURAN_DATA || [];
const TOTAL_AYAHS = D.reduce((s, x) => s + x.count, 0);
const MEDIA_SURAHS = D.filter(s => s.img);                       // كل السور لها صور الآن
const LOCAL_AUDIO = D.filter(s => s.audioMode !== 'stream');   // تلاوة محلية آية-آية (العفاسي 38 سورة)
const VIDEO_SURAHS = D.filter(s => s.videos);
const MINSHAWI_SURAHS = D.filter(s => s.minshawi).length;
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const LS = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { } }
};

/* ------------------------------ أدوات عربية ------------------------------ */
const AR_DIGITS = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];
const ar = n => String(n).replace(/\d/g, d => AR_DIGITS[+d]);
const normalize = s => (s || '')
  .replace(/[\u064B-\u0652\u0670\u06D6-\u06ED\u0640\uFEFF]/g, '')  // تشكيل وتطويل
  .replace(/[ٱأإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي')
  .replace(/ة/g, 'ه').replace(/[^\u0621-\u064A0-9 ]/g, '')
  .replace(/\s+/g, ' ').trim();
const tafsirOf = (n, i) => (window.TAFSIR || {})[n + '/' + i] || '';
const esc = s => (s || '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmtTime = t => {
  if (!isFinite(t) || t < 0) t = 0;
  const m = Math.floor(t / 60), s = Math.floor(t % 60);
  return ar(m) + ':' + ar(String(s).padStart(2, '0'));
};
const imgSrc = (s, ayah) => `assets/images/${s.img}/${ayah}.jpg`;
const audioSrc = s => s.audio;
/* بثّ التلاوة لكل السور عند الطلب (ملف لكل آية من CDN يدعم Range) */
const STREAM_BASE = {
  alafasy:  { label: 'مشاري العفاسي', url: g => `https://cdn.islamic.network/quran/audio/128/ar.alafasy/${g}.mp3` },
  husary:   { label: 'محمود خليل الحصري', url: g => `https://cdn.islamic.network/quran/audio/128/ar.husary/${g}.mp3` },
  minshawi: { label: 'محمد صديق المنشاوي', url: g => `https://cdn.islamic.network/quran/audio/128/ar.minshawi/${g}.mp3` }
};
const streamSrc = (s, i) => STREAM_BASE[S.reciter].url(s.g0 + i - 1);
const RECITER_LABEL = { alafasy: 'مشاري العفاسي', minshawi: 'محمد صديق المنشاوي', husary: 'محمود خليل الحصري' };
/* تلاوة محلية آية-آية: assets/audio/<reciter>/<surah>/<ayah>.mp3 */
const LOCAL_RECITERS = ['alafasy', 'minshawi'];          // قرّاء لهم ملفات محلية كاملة
/* هل توجد ملفات محلية لهذه السورة بهذا القارئ؟
   العفاسي: السور المحلية (٣٨) — المنشاوي: كل الـ١١٤ سورة */
const hasLocal = (s, rec) => rec === 'alafasy' ? s.audioMode !== 'stream' : !!s[rec];
const localReciterOf = s => hasLocal(s, S.reciter) ? S.reciter : (hasLocal(s, 'alafasy') ? 'alafasy' : 'minshawi');
const isPerAyahLocal = s => hasLocal(s, S.reciter) || hasLocal(s, 'alafasy') || hasLocal(s, 'minshawi');
const perAyahSrc = (s, i) => `assets/audio/${localReciterOf(s)}/${s.n}/${String(i).padStart(3, '0')}.mp3`;
const isStream = s => s.audioMode === 'stream';
const videoSrc = s => `assets/videos/${s.n}/surah.mp4`;
const posterSrc = s => `assets/posters_suar/16x9/${String(s.n).padStart(3,'0')}.jpg`;
/* بطاقة اسم السورة المصمَّمة (114): assets/surahs/<nnn>.jpg */
const cardSrc = s => s.card || `assets/surahs/${String(s.n).padStart(3, '0')}.jpg`;

/* -------------------------------- الحالة -------------------------------- */
const S = {
  surah: LS.get('noor.surah', 1),
  mode: LS.get('noor.mode', 'read'),
  theme: LS.get('noor.theme', 'dark'),
  qfs: LS.get('noor.qfs', 30),
  fav: new Set(LS.get('noor.fav', [1, 18, 36, 55, 67, 112])),
  filter: 'all',
  ayahFilter: '',
  // المشغّل
  playing: false,
  aIndex: 0,          // فهرس الآية الحالية داخل السورة
  repeat: false,
  showImg: true,
  hifz: false,
  bigpic: false,
  videoChapters: [],
  reciter: LS.get('noor.reciter', 'alafasy'),
  lastAyah: {}
};
const audio = new Audio();
audio.preload = 'metadata';

/* -------------------------------- العناصر -------------------------------- */
const el = {
  boot: $('#boot'), sidebar: $('#sidebar'), scrim: $('#scrim'),
  surahList: $('#surahList'), surahSearch: $('#surahSearch'), sbFilters: $('#sbFilters'),
  tbTitle: $('#tbTitle'), tbSub: $('#tbSub'), modes: $('#modes'),
  views: { home: $('#viewHome'), read: $('#viewRead'), ayah: $('#viewAyah'), video: $('#viewVideo') },
  mushaf: $('#mushaf'), surahHead: $('#surahHead'), surahNav: $('#surahNav'),
  ayahFeed: $('#ayahFeed'), ayahTitle: $('#ayahTitle'), ayahMeta: $('#ayahMeta'),
  mediaGrid: $('#mediaGrid'), surahGrid: $('#surahGrid'), continueCard: $('#continueCard'),
  readProgress: $('#readProgress span'),
  player: $('#player'), plTitle: $('#plTitle'), plSub: $('#plSub'), plPlay: $('#plPlay'),
  plTime: $('#plTime'), plSpeed: $('#plSpeed'), plRepeat: $('#plRepeat'),
  plProgress: $('#plProgress'), plPlayed: $('#plProgress .played'), plKnob: $('#plProgress .knob'),
  video: $('#surahVideo'), videoStage: $('#videoStage'), videoEmpty: $('#videoEmpty'),
  videoTitle: $('#videoTitle'), videoMeta: $('#videoMeta'), videoChapters: $('#videoChapters'),
  videoDownload: $('#videoDownload'),
  searchModal: $('#searchModal'), searchInput: $('#globalSearchInput'), searchResults: $('#searchResults'), searchCount: $('#searchCount'),
  ayahModal: $('#ayahModal'), amTitle: $('#amTitle'), amBody: $('#amBody'), amTafsir: $('#amTafsir'),
  toast: $('#toast')
};

/* --------------------------------- تنبيه --------------------------------- */
let toastT;
function toast(msg) {
  el.toast.textContent = msg;
  el.toast.classList.add('show');
  clearTimeout(toastT);
  toastT = setTimeout(() => el.toast.classList.remove('show'), 2200);
}

/* ============================== الشريط الجانبي ============================== */
function renderSidebar() {
  const q = normalize(el.surahSearch.value);
  let list = D.filter(s => {
    if (q && !(normalize(s.name).includes(q) || String(s.n) === q || s.en.toLowerCase().includes(q.toLowerCase()))) return false;
    if (S.filter === 'media') return !!s.img;
    if (S.filter === 'makki') return s.type === 'مكية';
    if (S.filter === 'madani') return s.type === 'مدنية';
    if (S.filter === 'fav') return S.fav.has(s.n);
    return true;
  });
  el.surahList.innerHTML = list.length ? list.map(s => `
    <div class="s-item ${s.n === S.surah ? 'active' : ''} ${S.fav.has(s.n) ? 'faved' : ''}" data-n="${s.n}">
      <div class="s-num"><b>${ar(s.n)}</b></div>
      <div class="s-body">
        <div class="s-name">${esc(s.name)}</div>
        <div class="s-meta">
          <span>${s.type}</span>•<span>${ar(s.count)} آية</span>
          <span class="s-badge media">${isPerAyahLocal(s) ? 'صوت+صورة' : 'صورة'}</span>
        </div>
      </div>
      <button class="s-fav" data-fav="${s.n}" title="حفظ في المفضلة">★</button>
    </div>`).join('') : '<div class="sr-empty">لا توجد نتائج مطابقة</div>';

  $$('.s-item', el.surahList).forEach(node => {
    node.addEventListener('click', e => {
      if (e.target.closest('[data-fav]')) return;
      goSurah(+node.dataset.n);
      closeSidebar();
    });
  });
  $$('[data-fav]', el.surahList).forEach(btn => {
    btn.addEventListener('click', e => {
      e.stopPropagation();
      const n = +btn.dataset.fav;
      S.fav.has(n) ? S.fav.delete(n) : S.fav.add(n);
      LS.set('noor.fav', [...S.fav]);
      renderSidebar();
      toast(S.fav.has(n) ? 'أُضيفت إلى محفوظاتك ★' : 'أُزيلت من محفوظاتك');
    });
  });
  $('#statSurahs').textContent = ar(114);
  $('#statAyahs').textContent = ar(TOTAL_AYAHS);
  $('#statMedia').textContent = ar(MEDIA_SURAHS.length);
}

/* ================================== الرئيسية ================================== */
function renderHome() {
  $('#hStatAyahs').textContent = ar(TOTAL_AYAHS);
  $('#hStatMedia').textContent = ar(MEDIA_SURAHS.length);
  const hl = $('#hStatLocal'); if (hl) hl.textContent = ar(LOCAL_AUDIO.length);
  const hm = $('#hStatMedia'); if (hm) hm.textContent = ar(D.filter(s => s.img).length);
  $('#hStatVideos').textContent = ar(VIDEO_SURAHS.reduce((a, s) => a + s.count, 0));

  // تابع القراءة
  const s = D[S.surah - 1];
  const pct = Math.round(((S.surah - 1) / 114) * 100);
  el.continueCard.innerHTML = `
    <div class="continue-card">
      <div class="cc-art">${s.img ? `<img src="${imgSrc(s, 1)}" alt="">` : '<div style="display:grid;place-items:center;height:100%;color:var(--gold)">۞</div>'}</div>
      <div class="cc-body">
        <b>سورة ${esc(s.name)}</b>
        <span>${s.type} • ${ar(s.count)} آية • الجزء ${ar(s.juz[0])}${s.img ? ' • بصوت وصورة' : ''}</span>
        <div class="cc-bar"><i style="width:${pct}%"></i></div>
      </div>
      <button class="btn primary" id="ccGo">متابعة القراءة</button>
      <button class="btn ghost" id="ccListen">▶ التلاوة</button>
      ${s.videos ? '<button class="btn ghost" id="ccVideo">🎬 الفيديو</button>' : ''}
    </div>`;
  $('#ccGo').onclick = () => goSurah(s.n, S.mode === 'home' ? 'read' : S.mode);
  if ($('#ccListen')) $('#ccListen').onclick = () => { goSurah(s.n, 'read'); setTimeout(() => playAyah(0), 500); };
  if ($('#ccVideo')) $('#ccVideo').onclick = () => setMode('video');

  // شريط التغطية
  const cov = $('#coverage');
  if (cov) {
    const imgs = D.reduce((a, s) => a + s.count, 0);
    cov.innerHTML = `
      <div class="cov"><b>${ar(imgs)}/٦٢٣٦</b> صورة آية <span class="bar"><i style="width:100%"></i></span></div>
      <div class="cov"><b>${ar(D.length)}/١١٤</b> سورة مصوّرة <span class="bar"><i style="width:100%"></i></span></div>
      <div class="cov"><b>${ar(D.length)}/١١٤</b> سورة بتلاوة <span class="bar"><i style="width:100%"></i></span></div>
      <div class="cov gold"><b>${ar(MINSHAWI_SURAHS)}/١١٤</b> سورة بصوت المنشاوي (محلي)</div>
      <div class="cov gold"><b>${ar(LOCAL_AUDIO.length)}</b> تلاوة محلية متزامنة (العفاسي)</div>
      <div class="cov gold"><b>${ar(VIDEO_SURAHS.length)}</b> فيديو آية آية</div>`;
  }

  // شبكة الوسائط
  const mq = normalize(($('#mediaSearch')?.value) || '');
  const mediaList = mq ? MEDIA_SURAHS.filter(x => normalize(x.name).includes(mq) || String(x.n) === mq) : MEDIA_SURAHS;
  el.mediaGrid.innerHTML = mediaList.map(x => `
    <div class="mcard" data-n="${x.n}" data-video="${x.videos ? 1 : 0}">
      <img src="${cardSrc(x)}" alt="بطاقة سورة ${esc(x.name)}" loading="lazy">
      <div class="mcard-grad"></div>
      ${x.videos ? '<div class="mcard-tag">فيديو آية آية</div>' : `<div class="mcard-tag" style="background:rgba(212,175,95,.16);color:#f0dca6;border-color:rgba(212,175,95,.35)">صورة كل آية${x.audioMode!=='stream' ? ' + تلاوة محلية' : ''}</div>`}
      <div class="mcard-body">
        <b>${esc(x.name)}</b>
        <span><i class="mcard-play">▶</i> ${x.type} • ${ar(x.count)} آية • ${ar(x.count)} صورة${x.minshawi ? ' • تلاوة المنشاوي' : ''}</span>
      </div>
    </div>`).join('');
  $$('.mcard', el.mediaGrid).forEach(c => c.addEventListener('click', () => {
    const n = +c.dataset.n;
    goSurah(n, 'ayah');
  }));

  // الفهرس
  const juzList = [...new Set(D.flatMap(s => s.juz))].sort((a, b) => a - b);
  $('#juzFilter').innerHTML = juzList.map(j => `<button class="chip" data-juz="${j}">الجزء ${ar(j)}</button>`).join('');
  $$('#juzFilter .chip').forEach(b => b.addEventListener('click', () => {
    const j = +b.dataset.juz;
    const first = D.find(s => s.juz.includes(j));
    if (first) { goSurah(first.n); }
  }));

  el.surahGrid.innerHTML = D.map(s => `
    <div class="gcard has-card" data-n="${s.n}" title="بطاقة سورة ${esc(s.name)}">
      <img class="gcard-art" src="${cardSrc(s)}" alt="بطاقة سورة ${esc(s.name)} — ${s.type} • ${ar(s.count)} آية" loading="lazy">
      <div class="gcard-veil"></div>
      <div class="gcard-badge">${ar(s.n)}</div>
    </div>`).join('');
  $$('.gcard', el.surahGrid).forEach(c => c.addEventListener('click', () => goSurah(+c.dataset.n)));
}

/* ================================== القراءة ================================== */
function renderRead() {
  const s = D[S.surah - 1];
  document.documentElement.style.setProperty('--qfs', S.qfs + 'px');
  el.surahHead.innerHTML = `
    <div class="sh-orn">۞ ۞ ۞</div>
    <h2 class="sh-name">سورة ${esc(s.name)}</h2>
    <div class="sh-meta">
      <span>${s.type}</span><span>${ar(s.count)} آية</span>
      <span>الجزء <i>${ar(s.juz[0])}</i>${s.juz.length > 1 ? '–' + ar(s.juz[s.juz.length - 1]) : ''}</span>
      <span style="color:var(--accent)">صورة لكل آية</span>
      <span style="color:var(--gold-soft)">${isPerAyahLocal(s) ? 'تلاوة محلية آية آية' : 'تلاوة آية آية (بثّ)'}</span>
    </div>
    <div class="sh-actions">
      <button class="btn primary sm" id="rhPlay">▶ تشغيل التلاوة${isStream(s) ? ' آية آية' : ' مع المتابعة'}</button>
      <select class="pl-speed" id="rhReciter" title="اختيار القارئ">
        ${Object.entries(STREAM_BASE).map(([k, v]) => `<option value="${k}" ${S.reciter === k ? 'selected' : ''}>${v.label}${LOCAL_RECITERS.includes(k) ? ' ⬇ محلي' : ''}</option>`).join('')}
      </select>
      ${s.videos ? '<button class="btn ghost sm" id="rhVideo">🎬 فيديو السورة</button>' : ''}
      <button class="btn ghost sm" id="rhAyah">عرض آية آية</button>
      <button class="btn ghost sm" id="rhCopy">نسخ السورة</button>
      <a class="btn ghost sm" href="https://quran.com/${s.n}" target="_blank" rel="noopener">المصدر ↗</a>
    </div>`;

  const tokens = s.ayahs.map(a => {
    const num = `<span class="a-marker" data-a="${a.i}" title="الآية ${ar(a.i)}">${ar(a.i)}</span>`;
    const saj = a.sajda ? '<span class="sajda-mark" title="آية سجدة">۩</span>' : '';
    return `<span class="a-token" data-a="${a.i}">${esc(a.t)}${saj}${num}</span>`;
  }).join(' ');

  el.mushaf.innerHTML = `
    ${s.n !== 1 && s.n !== 9 ? '<div class="bismala">بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ</div>' : ''}
    <div id="mushafBody">${tokens}</div>`;

  $$('.a-token', el.mushaf).forEach(t => t.addEventListener('click', () => openAyahModal(+t.dataset.a)));
  $$('.a-marker', el.mushaf).forEach(m => m.addEventListener('click', e => {
    e.stopPropagation();
    const i = +m.dataset.a;
    playAyah(i - 1);
  }));

  if ($('#rhPlay')) $('#rhPlay').onclick = () => playAyah(0);
  if ($('#rhReciter')) $('#rhReciter').onchange = e => {
    S.reciter = e.target.value; LS.set('noor.reciter', S.reciter);
    toast('القارئ: ' + STREAM_BASE[S.reciter].label);
    if (S.playing) playAyah(S.aIndex);
  };
  if ($('#rhVideo')) $('#rhVideo').onclick = () => setMode('video');
  $('#rhAyah').onclick = () => setMode('ayah');
  $('#rhCopy').onclick = () => {
    const txt = s.name + '\n\n' + s.ayahs.map(a => `${a.t} ﴿${ar(a.i)}﴾`).join(' ');
    navigator.clipboard?.writeText(txt).then(() => toast('تم نسخ السورة كاملة'), () => toast('تعذّر النسخ'));
  };

  renderSurahNav();
}

function renderSurahNav() {
  const prev = D[S.surah - 2], next = D[S.surah];
  el.surahNav.innerHTML = `
    ${prev ? `<button class="nav-btn" id="navPrev">→<div><small>السورة السابقة</small><b>${esc(prev.name)}</b></div></button>` : '<span></span>'}
    ${next ? `<button class="nav-btn" id="navNext" style="flex-direction:row-reverse"><div style="text-align:end"><small>السورة التالية</small><b>${esc(next.name)}</b></div>←</button>` : '<span></span>'}`;
  if ($('#navPrev')) $('#navPrev').onclick = () => goSurah(prev.n, 'read');
  if ($('#navNext')) $('#navNext').onclick = () => goSurah(next.n, 'read');
}

/* ================================== آية آية ================================== */
function renderAyahView() {
  const s = D[S.surah - 1];
  document.documentElement.style.setProperty('--qfs', Math.max(24, S.qfs - 3) + 'px');
  el.ayahTitle.textContent = `سورة ${s.name}`;
  el.ayahMeta.innerHTML = `${s.type} • ${ar(s.count)} آية${s.audio ? ' • <span style="color:var(--accent)">تلاوة+صورة</span>' : ' • النص فقط'}`;

  el.ayahFeed.innerHTML = s.ayahs.map(a => {
    const media = S.showImg
      ? (s.img
        ? `<div class="ac-media" data-zoom="${a.i}">
             <img src="${imgSrc(s, a.i)}" alt="صورة الآية ${ar(a.i)} من سورة ${esc(s.name)}" loading="lazy">
             <div class="ac-num">${ar(a.i)}</div>
             <div class="ac-actions">
               <button data-act="copy" data-a="${a.i}" title="نسخ">⧉</button>
               <button data-act="share" data-a="${a.i}" title="مشاركة">↗</button>
               <button data-act="save" data-a="${a.i}" title="تحميل الصورة">⤓</button>
             </div>
           </div>`
        : '')
      : '';

    return `
      <article class="ayah-card" id="ac-${a.i}" data-a="${a.i}">
        ${media}
        <div class="ac-body">
          <p class="ac-text">${esc(a.t)}${a.sajda ? ' <span class="sajda-mark">۩</span>' : ''}</p>
          <div class="a-tafsir">${esc(tafsirOf(s.n, a.i))}</div>
          <div class="ac-foot">
            <div class="ac-playrow">
              <button class="ac-play" data-a="${a.i}">▶ استماع</button>
              <span>﴿${ar(a.i)}﴾</span>
              <span class="muted">صفحة ${ar(a.p)}</span>
            </div>
            <div style="display:flex;gap:6px;align-items:center">
              ${s.videos ? `<button class="ac-video" data-vid="${a.i}" title="تشغيل فيديو هذه الآية">🎬 ${fmtTime(startOf(s, a.i - 1))}</button>` : ''}
              <button class="ac-video" data-full="${a.i}" title="عرض الآية كاملة">⤢</button>
            </div>
          </div>
        </div>
      </article>`;
  }).join('') || '<div class="no-media">لا توجد صور لهذه السورة في الأرشيف — استعرض النص من وضع القراءة.</div>';

  if (!s.img) {
    // لا توجد صور: بطاقات نصية أنيقة مع إمكانية الاستماع
    el.ayahFeed.innerHTML = `
      <div class="no-media" style="grid-column:1/-1;display:flex;align-items:center;gap:12px;justify-content:center;padding:16px">
        <span>۞</span> صور الآيات لهذه السورة غير موجودة في الأرشيف — هذا عرض نصي كامل${s.audio ? ' مع التلاوة' : ''}.
        <button class="btn ghost sm" id="goReadFromEmpty">وضع القراءة المتصلة</button>
      </div>` +
      s.ayahs.map(a => `
        <article class="ayah-card" id="ac-${a.i}" data-a="${a.i}">
          <div class="ac-body">
            <p class="ac-text">${esc(a.t)}${a.sajda ? ' <span class="sajda-mark">۩</span>' : ''}</p>
          <div class="a-tafsir">${esc(tafsirOf(s.n, a.i))}</div>
            <div class="ac-foot">
              <div class="ac-playrow">
                <button class="ac-play" data-a="${a.i}">▶ استماع</button>
                <span>﴿${ar(a.i)}﴾</span><span class="muted">صفحة ${ar(a.p)}</span>
              </div>
              <button class="ac-video" data-full="${a.i}" title="عرض">⤢</button>
            </div>
          </div>
        </article>`).join('');
    el.ayahFeed.querySelector('#goReadFromEmpty').onclick = () => setMode('read');
    $$('.ac-play', el.ayahFeed).forEach(b => b.addEventListener('click', () => playAyah(+b.dataset.a - 1)));
    $$('.ac-video', el.ayahFeed).forEach(b => b.addEventListener('click', () => openAyahModal(+b.dataset.full)));
    $$('.ayah-card', el.ayahFeed).forEach(c => c.addEventListener('click', () => { if (S.hifz) c.classList.toggle('revealed'); }));
    return;
  }

  // أحداث
  $$('.ac-play', el.ayahFeed).forEach(b => b.addEventListener('click', () => playAyah(+b.dataset.a - 1)));
  $$('.ac-video', el.ayahFeed).forEach(b => b.addEventListener('click', () => {
    const a = +b.dataset.vid;
    if (b.dataset.vid) { setMode('video'); setTimeout(() => seekVideoTo(a), 320); }
    else openAyahModal(+b.dataset.full);
  }));
  $$('.ac-actions button', el.ayahFeed).forEach(b => b.addEventListener('click', async e => {
    e.stopPropagation();
    const a = +b.dataset.a;
    if (b.dataset.act === 'copy') { copyAyah(a); }
    if (b.dataset.act === 'share') { shareAyah(a); }
    if (b.dataset.act === 'save') { downloadImage(s, a); }
  }));
  $$('.ac-media', el.ayahFeed).forEach(m => m.addEventListener('click', () => openAyahModal(+m.dataset.zoom)));
  $$('.ayah-card', el.ayahFeed).forEach(c => {
    c.addEventListener('mouseenter', () => { if (S.hifz) { } });
    c.addEventListener('touchstart', () => { if (S.hifz) c.classList.toggle('revealed'); }, { passive: true });
    c.addEventListener('click', () => { if (S.hifz) c.classList.toggle('revealed'); });
  });
}

/* ================================== الفيديو ================================== */
function syncConfOf(s) {
  if (s.videoSync) return { conf: 1, method: s.videoSync };   // فيديو مبني على ملفات الآيات ⇒ تزامن تام
  const m = s.timingMeta || {};
  if (m.conf != null) return { conf: m.conf, method: m.method };
  if (s.audioMode !== 'stream') return { conf: 0.3, method: 'proportional' };
  return { conf: 0, method: 'verse-audio' };   // ملف لكل آية: تطابق تام بلا توقيتات
}
const METHOD_AR = { 'silence-exact': 'مطابقة تامة للوقفات', 'silence-dp': 'محاذاة على الوقفات', 'proportional': 'تقديري',
                    'verse-audio': 'ملف مستقل لكل آية' };
function renderSyncPill() {
  const s = D[S.surah - 1];
  const pill = $('#syncPill');
  const c = syncConfOf(s);
  if (c.method === 'verse-audio' || c.method === 'minshawi-synced' || c.method === 'alafasy-synced') {
    pill.classList.remove('low');
    $('#syncConf').textContent = '١٠٠٪';
    pill.title = c.method === 'verse-audio'
      ? 'تطابق تام: لكل آية ملف تلاوة مستقل، فلا يمكن أن تسبق التلاوة الصورة أو تتأخر عنها'
      : 'فيديو مبني على ملف تلاوة مستقل لكل آية: مدة كل مشهد = مدة آيتها بالضبط ⇒ تطابق تام بين الصوت والصورة والنص';
    return;
  }
  if (!s.audio || !s.timingMeta) { pill.style.opacity = .45; $('#syncConf').textContent = '—'; pill.classList.add('low'); return; }
  pill.classList.toggle('low', c.conf < 0.8);
  $('#syncConf').textContent = Math.round(c.conf * 100) + '٪';
  pill.title = `دقة المزامنة: ${Math.round(c.conf * 100)}٪ — الطريقة: ${METHOD_AR[c.method] || c.method}` +
    (s.timingMeta.segments ? ` • مقاطع صوتية: ${ar(s.timingMeta.segments)}` : '');
}

function renderVideo() {
  const s = D[S.surah - 1];
  renderSyncPill();
  el.videoTitle.textContent = `سورة ${s.name}`;
  el.videoMeta.textContent = `${s.type} • ${ar(s.count)} آية • فيديو آية آية مع التلاوة`;

  const made = VE.made[s.n];
  const noVideo = (!hasPlayableVideo(s)) || (demoNoVideo() && !made);
  if (noVideo) {
    $('.video-wrap').classList.add('no-video');
    el.video.pause?.();
    el.video.removeAttribute('src');
    el.video.load();
    el.videoEmpty.classList.add('show');
    const note = $('#videoEmpty .ve-demo-note');
    if (demoNoVideo()) {
      if (!note) {
        const d = document.createElement('p');
        d.className = 've-demo-note';
        d.style.cssText = 'margin-top:10px;font-size:12.5px;color:var(--gold,#d4af5f);opacity:.9';
        d.textContent = 'الوضع التجريبي مُفعّل (Ctrl+Shift+D للإيقاف) — السورة لها فيديو أصلًا.';
        el.videoEmpty.appendChild(d);
      }
    } else if (note) note.remove();
    el.videoChapters.innerHTML = VIDEO_SURAHS.map(v => `
      <button class="chap" data-goto="${v.n}">
        <b>${ar(v.n)}</b><span>${esc(v.name)}</span><i>🎬</i>
      </button>`).join('');
    $$('.chap[data-goto]', el.videoChapters).forEach(b => b.onclick = () => goSurah(+b.dataset.goto, 'video'));
    el.videoDownload.style.display = 'none';
    if ($('#vsGenerate')) { $('#vsGenerate').style.display = ''; $('#vsGenerate').textContent = '🎬 توليد فيديو هذه السورة'; }
    const srcBox0 = $('#vsSource');
    if (srcBox0) srcBox0.hidden = true;
    return;
  }
  $('.video-wrap').classList.remove('no-video');
  el.videoEmpty.classList.remove('show');
  el.video.src = videoPlaySrc(s);
  el.video.poster = made ? (made.poster || '') : posterSrc(s);
  el.video.load();
  el.videoDownload.style.display = '';
  if ($('#vsGenerate')) $('#vsGenerate').style.display = '';
  el.videoDownload.href = videoPlaySrc(s);
  el.videoDownload.setAttribute('download',
    `سورة-${s.name}.${made ? (made.mode === 'webm' ? 'webm' : 'mp4') : 'mp4'}`);
  // شارة المصدر
  const srcBox = $('#vsSource'), srcTxt = $('#vsSourceText');
  const saveBtn = $('#vsSave');
  if (saveBtn) {
    saveBtn.style.display = (made && veCanSave() && !made.saved) ? '' : 'none';
  }
  if (srcBox && srcTxt) {
    srcBox.hidden = !made;
    if (made) srcTxt.textContent = made.saved
      ? `محفوظ في المشروع ✅ — صار فيديو دائمًا لهذه السورة`
      : `فيديو مولَّد داخل المتصفح (${made.mode === 'webm' ? 'WebM' : 'MP4'}) • ` +
        `${(made.size / 1e6).toFixed(1)} MB — احفظه في المشروع أو حمّله ليبقى بعد إغلاق الصفحة`;
  }

  el.videoChapters.innerHTML = s.ayahs.map(a => `
    <button class="chap" data-seek="${a.i - 1}">
      <b>${ar(a.i)}</b><span>${esc(a.t.slice(0, 46))}${a.t.length > 46 ? '…' : ''}</span>
      <i>${fmtTime(startOf(s, a.i - 1))}</i>
    </button>`).join('');
  $$('.chap[data-seek]', el.videoChapters).forEach(b => b.onclick = () => seekVideoTo(+b.dataset.seek + 1));
}

function seekVideoTo(ayahNum) {
  const s = D[S.surah - 1];
  if (!s.videos) return;
  const i = ayahNum - 1;
  const t = startOf(s, i);
  // تحديث اللوحة فورًا (استجابة بصرية)
  showNowPlaying(i);
  const apply = () => {
    try { el.video.currentTime = Math.max(0, t); } catch (e) { }
    el.video.play().catch(() => { });
  };
  if (el.video.readyState >= 1) apply();
  else {
    el.video.addEventListener('loadedmetadata', apply, { once: true });
    el.video.load();
  }
}

function showNowPlaying(idx) {
  const s = D[S.surah - 1];
  if (idx == null || idx < 0 || !s.ayahs[idx]) return;
  const a = s.ayahs[idx];
  const na = $('#vnAyah'), nt = $('#vnText'), ns = $('#vnSync'), nm = $('#vnMethod');
  if (!na) return;
  na.textContent = `${ar(a.i)} / ${ar(s.count)}`;
  nt.textContent = a.t;
  const c = syncConfOf(s);
  ns.textContent = `مزامنة ${Math.round(c.conf * 100)}٪`;
  nm.textContent = METHOD_AR[c.method] || '';
  $$('.chap', el.videoChapters).forEach((el2, i2) => el2.classList.toggle('on', i2 === idx));
}

el.video?.addEventListener('timeupdate', () => {
  const s = D[S.surah - 1];
  if (!s.timings || !s.videos) return;
  const t = el.video.currentTime;
  const idx = indexAt(s, t);
  showNowPlaying(idx);
  const active = $('.chap.on', el.videoChapters);
  if (active && !el.video.paused) active.scrollIntoView({ block: 'nearest' });
  S.videoIdx = idx;
});

/* ================================ المشغّل الصوتي ================================ */

/* ---------- محاذاة دقيقة: حدود العرض ---------- */
// bounds[i] = اللحظة التي يبدأ فيها عرض الآية i+1 (منتصف الوقفة بين الآيتين)
// timing[i] = [بداية التلاوة الفعلية للآية، نهايتها] ← لأزرار الاستماع/الانتقال
function boundsOf(s) {
  if (s.bounds && s.bounds.length === s.count + 1) return s.bounds;
  // فيديو مبني من ملفات آية-آية: حدود محسوبة من مدد الصوت (تُخزَّن في data.js)
  if (!s.timings) {
    const span = (s.audioDur || s.count * 9) / s.count;
    const b = [];
    for (let i = 0; i <= s.count; i++) b.push(+(i * span).toFixed(2));
    return b;
  }
  const b = [0];
  for (let i = 1; i < s.count; i++) b.push((s.timings[i - 1][1] + s.timings[i][0]) / 2);
  b.push(s.audioDur || (s.timings[s.count - 1][1] + 2));
  return b;
}
function indexAt(s, t) {
  const b = boundsOf(s);
  let lo = 0, hi = s.count - 1;
  for (let i = 0; i < s.count; i++) if (t >= b[i] && t < b[i + 1]) return i;
  return t < 0 ? 0 : s.count - 1;
}
function startOf(s, i) {              // لحظة الدخول إلى الآية (بداية العرض)
  const b = boundsOf(s); return Math.max(0, b[i] + 0.05);
}
function speakStartOf(s, i) {         // لحظة بدء التلاوة الفعلية (بعد الوقفة بقليل)
  return s.timings ? Math.max(0, s.timings[i][0] - 0.1) : startOf(s, i);
}

function playAyah(index) {
  const s = D[S.surah - 1];
  index = Math.max(0, Math.min(index, s.ayahs.length - 1));
  S.aIndex = index;
  S.lastAyah[s.n] = index;
  if (isPerAyahLocal(s) || isStream(s)) { playVerseAyah(s, index); return; }
  if (!s.audio) { toast('لا توجد تلاوة لهذه السورة'); return; }
  const src = new URL(audioSrc(s), location.href).href;
  const startAt = speakStartOf(s, index);

  const applySeek = () => {
    if (S.pendingSeek == null) return;
    if (audio.readyState >= 1) {
      try { audio.currentTime = S.pendingSeek; } catch (e) { }
      S.pendingSeek = null;
    }
  };
  if (audio.src !== src) {
    S.pendingSeek = startAt;
    audio.src = src;
    audio.load();
    audio.addEventListener('loadedmetadata', applySeek, { once: true });
    audio.addEventListener('canplay', applySeek, { once: true });
  } else {
    S.pendingSeek = startAt;
    applySeek();
  }
  if (!audio.paused) { /* سيُعاد الضبط فورًا */ }
  audio.play().catch(() => toast('تشغيل الصوت يحتاج تفاعلًا من المستخدم'));
  S.playing = true;
  updatePlayerUI();
  highlightAyah();
}

function playVerseAyah(s, index) {
  const src = isPerAyahLocal(s) ? perAyahSrc(s, index + 1) : streamSrc(s, index + 1);
  S.pendingSeek = null;
  if (audio.src !== src) { audio.src = src; audio.load(); }
  audio.play().catch(() => toast('تعذّر تشغيل التلاوة — تحقق من الاتصال'));
  S.playing = true;
  updatePlayerUI();
  highlightAyah();
}

function updatePlayerUI() {
  const s = D[S.surah - 1];
  el.player.classList.toggle('show', true);
  el.player.classList.toggle('playing', !audio.paused);
  el.plTitle.textContent = `سورة ${s.name} — الآية ${ar(S.aIndex + 1)}`;
  const rLabel = isPerAyahLocal(s) ? RECITER_LABEL[localReciterOf(s)] : STREAM_BASE[S.reciter].label;
  el.plSub.textContent = (isPerAyahLocal(s) || isStream(s))
    ? `تلاوة: ${rLabel} • الآية ${ar(S.aIndex + 1)}${isPerAyahLocal(s) ? ' • محلي' : ' • بثّ'}`
    : (s.audio ? `تلاوة: ${RECITER_LABEL[S.reciter] || 'محمد صديق المنشاوي'}` : 'لا يوجد صوت');
  el.plRepeat.classList.toggle('on', S.repeat);
  el.plSpeed.value = String(audio.playbackRate || 1);
}

function highlightAyah() {
  $$('.a-token', el.mushaf).forEach(t => t.classList.toggle('hl', +t.dataset.a === S.aIndex + 1));
  $$('.a-marker', el.mushaf).forEach(m => m.classList.toggle('on', +m.dataset.a === S.aIndex + 1));
  $$('.ayah-card', el.ayahFeed).forEach(c => c.classList.toggle('playing', +c.dataset.a === S.aIndex + 1));
  $$('.ac-play', el.ayahFeed).forEach(b => {
    const on = +b.dataset.a === S.aIndex + 1 && !audio.paused;
    b.classList.toggle('on', on);
    b.textContent = on ? '❚❚ إيقاف' : '▶ استماع';
  });
  const card = $(`.ayah-card[data-a="${S.aIndex + 1}"]`, el.ayahFeed);
  if (card && !audio.paused && S.mode === 'ayah' && isPerAyahLocal(D[S.surah - 1])) {
    const r = card.getBoundingClientRect();
    if (r.top < 80 || r.bottom > innerHeight - 120) card.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
  // تقدم القراءة
  const s = D[S.surah - 1];
  const pct = ((S.surah - 1) + (S.aIndex + 1) / s.count) / 114 * 100;
  el.readProgress.style.width = pct + '%';
}

audio.addEventListener('timeupdate', () => {
  const s = D[S.surah - 1];
  if (isPerAyahLocal(s) || isStream(s) || !s.timings) return;
  const t = audio.currentTime;
  const p = audio.duration ? (t / audio.duration * 100) : 0;
  el.plPlayed.style.width = p + '%';
  el.plKnob.style.insetInlineStart = p + '%';
  el.plTime.textContent = `${fmtTime(t)} / ${fmtTime(audio.duration)}`;
  // التزامن الذكي: أي آية نسمعها الآن؟
  const idx = indexAt(s, t);
  if (idx !== S.aIndex) { S.aIndex = idx; highlightAyah(); updatePlayerUI(); }
});

audio.addEventListener('play', () => { el.player.classList.add('playing'); highlightAyah(); });
audio.addEventListener('pause', () => { el.player.classList.remove('playing'); highlightAyah(); });
audio.addEventListener('ended', () => {
  const s = D[S.surah - 1];
  el.player.classList.remove('playing');
  if (S.repeat) { playAyah(S.aIndex); return; }
  if (isPerAyahLocal(s) || isStream(s)) {   // تلقائيًا إلى الآية التالية، ثم السورة التالية
    if (S.aIndex < s.count - 1) playAyah(S.aIndex + 1);
    else if (S.surah < 114) { goSurah(s.n + 1, S.mode === 'home' ? 'read' : S.mode); setTimeout(() => playAyah(0), 900); }
    else highlightAyah();
    return;
  }
  if (S.aIndex < s.count - 1) playAyah(S.aIndex + 1);
  else highlightAyah();
});
audio.addEventListener('error', () => {
  if (!audio.src) return;
  const s = D[S.surah - 1];
  toast(isPerAyahLocal(s) ? 'تعذّر تحميل تلاوة هذه الآية من الملف المحلي' :
        isStream(s) ? 'تعذّر تحميل تلاوة هذه الآية — تحقق من الاتصال أو اختر قارئًا آخر' : 'تعذّر تحميل ملف التلاوة');
});

/* ================================ التنقل والمظهر ================================ */
/* ---------- سجل التنقل: يجعل زر الرجوع في المتصفح يعمل بين الصفحات ---------- */
const Nav = {
  ready: false,
  suppress: false,
  build() {
    const onHome = el.views.home.classList.contains('active');
    const st = onHome ? { v: 'home' } : { v: 'surah', s: S.surah, m: S.mode };
    if (el.ayahModal.classList.contains('show') && S.modalAyah) st.a = S.modalAyah;
    return st;
  },
  push() {
    if (!this.ready || this.suppress) return;
    const st = this.build();
    const cur = history.state || {};
    if (cur.v === st.v && cur.s === st.s && cur.m === st.m && cur.a === st.a) return;
    const url = st.v === 'home' ? location.pathname + location.search
      : location.pathname + location.search + '#s' + st.s + '/' + (st.m || 'read');
    history.pushState(st, '', url);
  },
  apply(st) {
    if (!st) return;
    this.suppress = true;
    try {
      el.ayahModal.classList.remove('show');
      S.modalAyah = null;
      if (st.v === 'home' || !st.s) {
        Object.values(el.views).forEach(v => v.classList.remove('active'));
        el.views.home.classList.add('active');
      } else {
        goSurah(st.s, st.m || 'read');
        if (st.a) openAyahModal(st.a);
      }
      window.scrollTo({ top: 0 });
    } finally {
      this.suppress = false;
    }
  }
};
addEventListener('popstate', e => {
  if (e.state) Nav.apply(e.state);
  else Nav.apply({ v: 'home' });
});
// تغيير الرابط يدويًا (#s18/ayah) أو لصق رابطه في نفس التبويب
addEventListener('hashchange', () => {
  const m = /^#s(\d+)(?:\/(read|ayah|video))?$/.exec(location.hash || '');
  const st = m ? { v: 'surah', s: +m[1], m: m[2] || 'read' } : { v: 'home' };
  const cur = history.state || {};
  if (Nav.suppress || (cur.v === st.v && cur.s === st.s && cur.m === st.m)) return;
  Nav.apply(st);
});

function setMode(mode) {
  if (mode === 'home') { $('#homeBtn').click(); return; }
  S.mode = mode;
  LS.set('noor.mode', mode);
  $$('.mode', el.modes).forEach(b => b.classList.toggle('active', b.dataset.mode === mode));
  Object.entries(el.views).forEach(([k, v]) => v.classList.toggle('active', k === mode));
  if (mode === 'read') renderRead();
  if (mode === 'ayah') renderAyahView();
  if (mode === 'video') renderVideo();
  if (mode !== 'video') { try { el.video.pause(); } catch (e) { } }
  window.scrollTo({ top: 0, behavior: 'smooth' });
  Nav.push();
}

function goSurah(n, mode) {
  S.surah = Math.max(1, Math.min(114, n));
  S.aIndex = 0;
  LS.set('noor.surah', S.surah);
  audio.pause();
  audio.removeAttribute('src');
  const s = D[S.surah - 1];
  el.tbTitle.textContent = `سورة ${s.name}`;
  el.tbSub.textContent = `${s.type} • ${ar(s.count)} آية • الجزء ${ar(s.juz[0])}`;
  renderSidebar();
  renderSyncPill();
  if (mode) S.mode = mode;
  setMode(S.mode || 'read');
}

function applyTheme(t) {
  document.documentElement.dataset.theme = t;
  LS.set('noor.theme', t);
}
function setFont(delta) {
  S.qfs = Math.max(20, Math.min(58, S.qfs + delta));
  LS.set('noor.qfs', S.qfs);
  document.documentElement.style.setProperty('--qfs', S.qfs + 'px');
}

/* ================================ نافذة الآية ================================ */
function openAyahModal(num) {
  const s = D[S.surah - 1];
  const a = s.ayahs[num - 1];
  el.amTitle.textContent = `سورة ${s.name} • الآية ${ar(num)}`;
  el.amBody.innerHTML = `
    ${s.img ? `<div class="am-media"><img src="${imgSrc(s, num)}" alt="صورة الآية ${ar(num)}"></div>` : ''}
    <div class="am-text">${esc(a.t)}${a.sajda ? ' ۩' : ''}</div>
    ${creditLine(s, num)}`;
  const tf = tafsirOf(s.n, num);
  el.amTafsir.innerHTML = tf ? '<b>التفسير الميسّر</b>' + esc(tf) : '';
  el.ayahModal.classList.add('show');
  S.modalAyah = num;
  Nav.push();
  $('#amPlay').onclick = () => { playAyah(num - 1); el.ayahModal.classList.remove('show'); };
  $('#amCopy').onclick = () => copyAyah(num);
  $('#amSave').onclick = () => downloadImage(s, num);
  $('#amShare').onclick = () => shareAyah(num);
}
function closeAyahModal(fromHistory) {
  el.ayahModal.classList.remove('show');
  S.modalAyah = null;
  if (!fromHistory) Nav.push();
}
$('#amClose').onclick = () => closeAyahModal();




/* ============================== الإسنادات ============================== */
const crNorm = s => String(s == null ? '' : s).replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).toLowerCase()
  .replace(/[\u064B-\u0652\u0670\u06D6-\u06ED\u0640\uFEFF]/g, '')
  .replace(/[ٱأإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي')
  .replace(/ة/g, 'ه').replace(/[^\u0621-\u064Aa-z0-9 ]/g, ' ')
  .replace(/\s+/g, ' ').trim();
function creditsRows(filter) {
  const C = window.CREDITS || {};
  const f = crNorm(filter);
  const rows = [];
  for (const k of Object.keys(C)) {
    const c = C[k], parts = k.split('/');
    const s = D.find(x => x.img === parts[0]);
    const ayah = +parts[1] || 0;
    const label = s ? `سورة ${s.name} • الآية ${ar(ayah)}` : k;
    const hay = crNorm(label + ' ' + (c.artist || '') + ' ' + (c.license || '') + ' ' + (s ? s.n + ' ' + s.en : ''));
    if (f && !hay.includes(f)) continue;
    rows.push({ n: s ? s.n : 999, ayah, label, c });
  }
  rows.sort((a, b) => a.n - b.n || a.ayah - b.ayah);
  return rows;
}
function renderCreditsList(filter) {
  const rows = creditsRows(filter);
  $('#crCount').textContent = ar(rows.length) + ' صورة';
  $('#creditsList').innerHTML = rows.map(r => `<div class="cr-row"><b>${esc(r.label)}</b>
      ${r.c.src ? `<a href="${esc(r.c.src)}" target="_blank" rel="noopener">Wikimedia Commons ↗</a>` : '<span class="muted">أرشيف المصدر</span>'}
      <span class="muted">${esc(r.c.license || '')} • ${esc((r.c.artist || '—').slice(0, 28))}</span></div>`).join('')
    || '<div class="sr-empty">لا نتائج مطابقة.</div>';
}
function openCredits() {
  renderCreditsList('');
  $('#crSearch').value = '';
  $('#creditsModal').classList.add('show');
}
$('#openCredits').onclick = openCredits;
$('#crClose').onclick = () => $('#creditsModal').classList.remove('show');
$('#crSearch').oninput = e => renderCreditsList(e.target.value);

function creditOf(s, num) {
  const C = window.CREDITS; if (!C) return null;
  return C[(s.img || '') + '/' + num] || null;
}
function creditLine(s, num) {
  const c = creditOf(s, num); if (!c) return '';
  const art = esc((c.artist || 'غير معروف').slice(0, 46));
  if (!c.src) return '<div class="am-credit">الصورة: ' + art + ' — <span class="lic">' + esc(c.license || '') + '</span></div>';
  if (String(c.theme || '').startsWith('gen:')) return '<div class="am-credit">الصورة: صورة مُولَّدة داخل المنظومة بأسلوب الأرشيف — <span class="lic">لا قيود</span></div>';
  return '<div class="am-credit">الصورة: <a href="' + esc(c.src) + '" target="_blank" rel="noopener">Wikimedia Commons</a>'
    + ' — ' + art + ' • <span class="lic">' + esc(c.license || '') + '</span></div>';
}
function copyAyah(num) {
  const s = D[S.surah - 1];
  const a = s.ayahs[num - 1];
  const txt = `${a.t} ﴿${ar(num)}﴾\n— سورة ${s.name}`;
  navigator.clipboard?.writeText(txt).then(() => toast('تم نسخ الآية'), () => toast('تعذّر النسخ'));
}
async function shareAyah(num) {
  const s = D[S.surah - 1];
  const a = s.ayahs[num - 1];
  const text = `${a.t} ﴿${ar(num)}﴾ — سورة ${s.name}`;
  if (navigator.share) {
    try { await navigator.share({ title: `سورة ${s.name}`, text }); return; } catch (e) { }
  }
  copyAyah(num);
  toast('تم نسخ الآية للمشاركة');
}
function downloadImage(s, num) {
  const a = document.createElement('a');
  a.href = imgSrc(s, num);
  a.download = `${s.name}-${num}.jpg`;
  a.click();
  toast('جارٍ تنزيل صورة الآية');
}

/* ================================ البحث الشامل ================================ */
let searchIdx = null;
function buildSearchIndex() {
  searchIdx = D.map(s => ({ n: s.n, name: s.name, ayahs: s.ayahs.map(a => ({ i: a.i, t: a.t, nt: normalize(a.t) })) }));
}
function runGlobalSearch(q) {
  const nq = normalize(q);
  if (nq.length < 2) {
    el.searchResults.innerHTML = '<div class="sr-empty">اكتب حرفين على الأقل للبحث…</div>';
    el.searchCount.textContent = ar(0);
    return;
  }
  const out = [];
  for (const s of searchIdx) {
    if (normalize(s.name).includes(nq)) out.push({ s, ayah: null });
    for (const a of s.ayahs) {
      if (a.nt.includes(nq)) out.push({ s, ayah: a });
      if (out.length > 400) break;
    }
    if (out.length > 400) break;
  }
  el.searchCount.textContent = ar(out.length);
  el.searchResults.innerHTML = out.length ? out.slice(0, 200).map(r => {
    if (!r.ayah) return `<div class="sr-item" data-n="${r.s.n}" data-i="1">
        <div class="sr-ref">سورة</div><div class="sr-text">${esc(r.s.name)} — ${ar(r.s.count)} آية</div></div>`;
    const txt = esc(r.ayah.t).replace(new RegExp('(' + q.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'g'), '<mark>$1</mark>');
    return `<div class="sr-item" data-n="${r.s.n}" data-i="${r.ayah.i}">
      <div class="sr-ref">سورة ${esc(r.s.name)} • الآية ${ar(r.ayah.i)}</div>
      <div class="sr-text">${txt}</div></div>`;
  }).join('') : '<div class="sr-empty">لا توجد آيات مطابقة — جرّب كلمة أقصر أو بدون تشكيل.</div>';

  $$('.sr-item', el.searchResults).forEach(it => it.onclick = () => {
    const n = +it.dataset.n, i = +it.dataset.i;
    el.searchModal.classList.remove('show');
    goSurah(n, 'ayah');
    setTimeout(() => {
      const card = $(`#ac-${i}`);
      if (card) { card.scrollIntoView({ block: 'center' }); card.classList.add('revealed'); }
    }, 420);
  });
}

/* ================================ الأحداث العامة ================================ */
function closeSidebar() { el.sidebar.classList.remove('open'); el.scrim.classList.remove('show'); }

$$('.mode', el.modes).forEach(b => b.onclick = () => setMode(b.dataset.mode));
$('#sbOpen').onclick = () => { el.sidebar.classList.add('open'); el.scrim.classList.add('show'); };
$('#sbClose').onclick = closeSidebar;
el.scrim.onclick = closeSidebar;
$('#homeBtn').onclick = () => {
  Object.values(el.views).forEach(v => v.classList.remove('active'));
  el.views.home.classList.add('active');
  window.scrollTo({ top: 0, behavior: 'smooth' });
  Nav.push();
};
$('#brandHome').onclick = e => { e.preventDefault(); $('#homeBtn').click(); };
$('#themeBtn').onclick = () => applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
$('#fontUp').onclick = () => setFont(2);
$('#fontDown').onclick = () => setFont(-2);
$('#fsBtn').onclick = () => {
  if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
  else document.exitFullscreen?.();
};
el.surahSearch.addEventListener('input', renderSidebar);
$$('.chip', el.sbFilters).forEach(c => c.onclick = () => {
  $$('.chip', el.sbFilters).forEach(x => x.classList.remove('active'));
  c.classList.add('active');
  S.filter = c.dataset.filter;
  renderSidebar();
});

// البحث في شبكة الوسائط
if ($('#mediaSearch')) {
  $('#mediaSearch').addEventListener('input', renderHome);
  $('#mediaOpenFirst').addEventListener('click', () => {
    const q = normalize($('#mediaSearch').value);
    const t = q ? MEDIA_SURAHS.find(x => normalize(x.name).includes(q) || String(x.n) === q) : MEDIA_SURAHS[0];
    if (!t) return toast('لا سورة بهذا الاسم');
    goSurah(t.n, 'ayah');
  });
}

// الرئيسية
$('#heroContinue').onclick = () => goSurah(S.surah, 'read');
$('#heroRandom').onclick = () => {
  const n = Math.floor(Math.random() * 114) + 1;
  goSurah(n, 'ayah');
};
$('#heroSearch').onclick = () => openSearch();
function openSearch() {
  el.searchModal.classList.add('show');
  setTimeout(() => el.searchInput.focus(), 60);
}
$('#globalSearchBtn').onclick = openSearch;
$('#searchClose').onclick = () => el.searchModal.classList.remove('show');
el.searchModal.addEventListener('click', e => { if (e.target === el.searchModal) el.searchModal.classList.remove('show'); });
el.ayahModal.addEventListener('click', e => { if (e.target === el.ayahModal) closeAyahModal(); });
el.searchInput.addEventListener('input', () => runGlobalSearch(el.searchInput.value));

// أزرار آية آية
$('#togImg').onclick = e => { S.showImg = !S.showImg; e.currentTarget.classList.toggle('active', S.showImg); renderAyahView(); };
$('#togHifz').onclick = e => { S.hifz = !S.hifz; e.currentTarget.classList.toggle('active', S.hifz); el.views.ayah.classList.toggle('hifz', S.hifz); toast(S.hifz ? 'وضع الحفظ: اضغط الآية لكشف النص' : 'أُلغي وضع الحفظ'); };
$('#togTafsir').onclick = e => {
  const on = el.views.ayah.classList.toggle('show-tafsir');
  e.currentTarget.classList.toggle('active', on);
  toast(on ? 'عرض التفسير الميسّر أسفل كل آية' : 'إخفاء التفسير');
};
$('#togMood').onclick = e => { S.bigpic = !S.bigpic; e.currentTarget.classList.toggle('active', S.bigpic); el.views.ayah.classList.toggle('bigpic', S.bigpic); };

// فيديو
$('#veGoAyah').onclick = () => setMode('ayah');

// اختيار القارئ داخل المشغّل
(function addReciterBtn() {
  const extra = $('.pl-extra');
  if (!extra) return;
  const sel = document.createElement('select');
  sel.className = 'pl-speed';
  sel.id = 'plReciter';
  sel.title = 'اختيار القارئ';
  sel.innerHTML = Object.entries(STREAM_BASE).map(([k, v]) => `<option value="${k}">${v.label}${LOCAL_RECITERS.includes(k) ? ' ⬇' : ''}</option>`).join('');
  sel.value = S.reciter;
  sel.onchange = () => {
    S.reciter = sel.value; LS.set('noor.reciter', S.reciter);
    toast('القارئ: ' + STREAM_BASE[S.reciter].label);
    if (S.playing) playAyah(S.aIndex);
  };
  extra.insertBefore(sel, extra.firstChild);
})();

// المشغّل
el.plPlay.onclick = () => { if (!audio.src) playAyah(0); else if (audio.paused) audio.play().catch(() => { }); else audio.pause(); };
$('#plPrev').onclick = () => playAyah(S.aIndex - 1);
$('#plNext').onclick = () => playAyah(S.aIndex + 1);
el.plRepeat.onclick = () => { S.repeat = !S.repeat; el.plRepeat.classList.toggle('on', S.repeat); toast(S.repeat ? 'تكرار الآية مُفعّل' : 'تكرار الآية مُتوقف'); };
el.plSpeed.onchange = () => { audio.playbackRate = +el.plSpeed.value; };
$('#plMute').onclick = e => { audio.muted = !audio.muted; e.currentTarget.textContent = audio.muted ? '🔇' : '🔈'; };
el.plProgress.onclick = e => {
  const r = el.plProgress.getBoundingClientRect();
  // RTL: النسبة تُحسب من اليمين
  const ratio = (r.right - e.clientX) / r.width;
  if (audio.duration) audio.currentTime = Math.max(0, Math.min(1, ratio)) * audio.duration;
};
el.video?.addEventListener('click', () => { });

// لوحة المفاتيح
document.addEventListener('keydown', e => {
  if (['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
    if (e.key === 'Escape') { el.searchModal.classList.remove('show'); closeAyahModal(); }
    return;
  }
  if (e.key === '/') { e.preventDefault(); openSearch(); }
  if (e.key === 'Escape') { el.searchModal.classList.remove('show'); closeAyahModal(); closeSidebar(); }
  if (e.key === 'ArrowLeft') { goSurah(S.surah + 1, S.mode); }
  if (e.key === 'ArrowRight') { goSurah(S.surah - 1, S.mode); }
  if (e.key === ' ') { e.preventDefault(); el.plPlay.click(); }
  if (e.key === 'n') playAyah(S.aIndex + 1);
  if (e.key === 'p') playAyah(S.aIndex - 1);
});

// تمرير: شريط تقدم + إخفاء/إظهار
let lastScroll = 0;
addEventListener('scroll', () => {
  const st = scrollY;
  const h = document.documentElement.scrollHeight - innerHeight;
  if (S.mode === 'read' || S.mode === 'ayah') el.readProgress.style.width = h > 0 ? (st / h * 100) + '%' : '0%';
  lastScroll = st;
}, { passive: true });

/* ================================ التشغيل ================================ */
let booted = false;
function boot() {
  if (booted) return;          // لا تشغيل مزدوج (يُصفّر الصفحة الحالية)
  booted = true;
  applyTheme(S.theme);
  document.documentElement.style.setProperty('--qfs', S.qfs + 'px');
  buildSearchIndex();
  renderSidebar();
  renderHome();
  const s = D[S.surah - 1];
  el.tbTitle.textContent = `سورة ${s.name}`;
  el.tbSub.textContent = `${s.type} • ${ar(s.count)} آية`;
  // نبدأ دائمًا من الواجهة الرئيسية
  $$('.mode', el.modes).forEach(b => b.classList.toggle('active', b.dataset.mode === S.mode));
  Object.entries(el.views).forEach(([k, v]) => v.classList.toggle('active', k === 'home'));
  renderRead(); renderAyahView(); renderVideo();
  // سجل التنقل: الحالة الابتدائية + استعادة الرابط المباشر
  Nav.ready = false;
  const m = /^#s(\d+)(?:\/(read|ayah|video))?$/.exec(location.hash || '');
  history.replaceState(m ? { v: 'surah', s: +m[1], m: m[2] || 'read' } : { v: 'home' },
                       '', location.pathname + location.search + (location.hash || ''));
  if (m) goSurah(+m[1], m[2] || 'read');
  Nav.ready = true;
  // إخفاء شاشة التحميل
  setTimeout(() => el.boot.classList.add('done'), 900);
  // مشغّل يظهر عند أول تفاعل صوتي
  el.player.classList.remove('show');
}
document.addEventListener('DOMContentLoaded', boot);
if (document.readyState !== 'loading') boot();

/* ===================== توليد الفيديو داخل المتصفح =====================
   لا يحتاج أي سيرفر: يجمع صور الآيات + تلاوة المنشاوي المحلية في ملف MP4
   عبر WebCodecs + mp4-muxer، ويسجّل كل آية عند مدة ملفها الصوتي نفسه. */
const VE = { busy: false, abort: false, made: {} };   // made[n] = { url, mode, at, size }

/* مصدر الفيديو الحالي: ملف المشروع أو توليد داخل المتصفح */
function videoPlaySrc(s) {
  const m = VE.made[s.n];
  return (m && m.url) ? m.url : videoSrc(s);
}
function hasPlayableVideo(s) {
  return !!s.videos || !!((VE.made[s.n] || {}).url);
}

/* --- الوضع التجريبي: معاملة كل السور كأنها بلا فيديو (لاختبار المولّد) --- */
function demoNoVideo() {
  try { return LS.get('noor.demoNoVideo', false) === true; } catch (e) { return false; }
}
function setDemoNoVideo(on) {
  try { LS.set('noor.demoNoVideo', !!on); } catch (e) { }
  VE.made = {};
  renderVideo();
  toast(on ? 'الوضع التجريبي: كل السور بلا فيديو — جرّب زر التوليد'
           : 'عُدنا لفيديوهات المشروع');
}

function veCtx() {
  let c = document.getElementById('videoCanvas');
  if (!c) {
    c = document.createElement('canvas');
    c.id = 'videoCanvas'; c.width = 1280; c.height = 720;
    document.body.appendChild(c);
  }
  return c;
}

function loadImage(src) {
  return new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => rej(new Error('img ' + src));
    im.src = src;
  });
}

/* يرسم إطار آية واحد: الصورة + شارات (اسم السورة، رقم الآية، النص، الشعار) */
function veDrawFrame(ctx, img, s, a) {
  const W = ctx.canvas.width, H = ctx.canvas.height;
  const r = Math.max(W / img.width, H / img.height);
  const dw = img.width * r, dh = img.height * r;
  ctx.drawImage(img, (W - dw) / 2, (H - dh) / 2, dw, dh);

  // تدرّجان أعلى/أسفل لقراءة النص
  let g = ctx.createLinearGradient(0, 0, 0, 160);
  g.addColorStop(0, 'rgba(4,7,10,.88)'); g.addColorStop(1, 'rgba(4,7,10,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, 160);
  g = ctx.createLinearGradient(0, H - 300, 0, H);
  g.addColorStop(0, 'rgba(4,7,10,0)'); g.addColorStop(1, 'rgba(4,7,10,.93)');
  ctx.fillStyle = g; ctx.fillRect(0, H - 300, W, 300);

  const gold = '#d4af5f';
  ctx.strokeStyle = gold; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(0, 2); ctx.lineTo(W, 2); ctx.stroke();

  // اسم السورة (يمين أعلى)
  ctx.textAlign = 'right'; ctx.textBaseline = 'alphabetic';
  ctx.fillStyle = '#f8eed6';
  ctx.font = '600 40px NotoKufiArabic, Amiri, serif';
  ctx.shadowColor = 'rgba(0,0,0,.7)'; ctx.shadowBlur = 8;
  ctx.fillText('سورة ' + s.name, W - 44, 66);
  ctx.shadowBlur = 0;
  ctx.font = '22px NotoKufiArabic, Amiri, serif';
  ctx.fillStyle = 'rgba(206,192,160,.92)';
  ctx.fillText(s.type + ' • ' + ar(s.count) + ' آية', W - 44, 100);

  // شارة رقم الآية (يسار أعلى)
  const cx = 80, cy = 68, R = 36;
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.fillStyle = 'rgba(8,14,12,.8)'; ctx.fill();
  ctx.strokeStyle = gold; ctx.lineWidth = 3; ctx.stroke();
  ctx.beginPath(); ctx.arc(cx, cy, R - 8, 0, Math.PI * 2);
  ctx.lineWidth = 1; ctx.strokeStyle = 'rgba(212,175,95,.45)'; ctx.stroke();
  ctx.textAlign = 'center'; ctx.fillStyle = '#f4e8c8';
  ctx.font = '26px Amiri, serif';
  ctx.fillText(ar(a.i), cx, cy + 9);

  // فاصل ذهبي
  const sepY = H - 250;
  ctx.strokeStyle = 'rgba(212,175,95,.5)'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(W / 2 - 90, sepY); ctx.lineTo(W / 2 - 18, sepY);
  ctx.moveTo(W / 2 + 18, sepY); ctx.lineTo(W / 2 + 90, sepY); ctx.stroke();
  ctx.beginPath(); ctx.arc(W / 2, sepY, 4, 0, Math.PI * 2); ctx.stroke();

  // نص الآية (يتكيّف مع الطول: حتى 3 أسطر)
  const text = String(a.t || '').replace(/\ufeff/g, '');
  let size = text.length <= 40 ? 56 : text.length <= 95 ? 46 : text.length <= 170 ? 38 : 31;
  const maxW = W - 220;
  const words = text.split(/\s+/);
  let lines = [], cur = '';
  const fit = () => {
    ctx.font = size + 'px Amiri, serif';
    lines = []; cur = '';
    for (const w of words) {
      const t = (cur ? cur + ' ' : '') + w;
      if (ctx.measureText(t).width <= maxW || !cur) cur = t;
      else { lines.push(cur); cur = w; }
    }
    if (cur) lines.push(cur);
  };
  fit();
  while (lines.length > 4 && size > 24) { size -= 2; fit(); }
  const lh = size * 1.55;
  const y0 = H - 120 - (lines.length - 1) * lh;
  ctx.textAlign = 'center'; ctx.fillStyle = '#fffcf2';
  ctx.shadowColor = 'rgba(0,0,0,.85)'; ctx.shadowBlur = 10;
  lines.forEach((l, i) => ctx.fillText(l, W / 2, y0 + i * lh));
  ctx.shadowBlur = 0;

  // الشعار + القارئ
  ctx.textAlign = 'left'; ctx.fillStyle = 'rgba(206,192,160,.85)';
  ctx.font = '20px NotoKufiArabic, Amiri, serif';
  ctx.fillText('تلاوة ' + (typeof RECITER_LABEL !== 'undefined' ? RECITER_LABEL[localReciterOf(s)] : 'الشيخ محمد صديق المنشاوي'), 46, H - 62);
  ctx.fillStyle = 'rgba(178,164,136,.75)'; ctx.font = '18px NotoKufiArabic, Amiri, serif';
  ctx.fillText('المصحف المرئي • نُور', 46, H - 34);

  // شريط تقدّم الآيات
  const total = s.count, idx = a.i - 1;
  const bw = Math.min(300, total * 6), bx = W - 46 - bw;
  ctx.fillStyle = 'rgba(255,255,255,.16)';
  ctx.fillRect(bx, H - 52, bw, 3);
  ctx.fillStyle = gold;
  ctx.fillRect(bx, H - 52, bw * ((idx + 1) / total), 3);
}

async function veLoadMuxerWebm() {
  if (window.WebMMuxer && window.WebMMuxer.Muxer) return;
  const urls = ['js/webm-muxer.js',
    'https://cdn.jsdelivr.net/npm/webm-muxer@5.1.1/build/webm-muxer.min.js',
    'https://unpkg.com/webm-muxer@5.1.1/build/webm-muxer.min.js'];
  let last;
  for (const u of urls) {
    try {
      await new Promise((res, rej) => {
        const sc = document.createElement('script');
        sc.src = u; sc.onload = res; sc.onerror = () => rej(new Error(u));
        document.head.appendChild(sc);
      });
      if (window.WebMMuxer) return;
    } catch (e) { last = e; }
  }
  throw new Error('تعذّر تحميل مكتبة الحفظ: ' + (last && last.message));
}

async function veLoadMuxer() {
  if (window.Mp4Muxer && window.Mp4Muxer.Muxer) return;
  const urls = [
    'js/mp4-muxer.js',
    'https://cdn.jsdelivr.net/npm/mp4-muxer@5.1.5/build/mp4-muxer.min.js',
    'https://unpkg.com/mp4-muxer@5.1.5/build/mp4-muxer.min.js'
  ];
  let last;
  for (const u of urls) {
    try { await new Promise((res, rej) => {
        const sc = document.createElement('script');
        sc.src = u; sc.onload = res; sc.onerror = () => rej(new Error(u));
        document.head.appendChild(sc);
      });
      if (window.Mp4Muxer) return;
    } catch (e) { last = e; }
  }
  throw new Error('تعذّر تحميل مكتبة الحفظ: ' + (last && last.message));
}

function veProgress(pct, line, count) {
  const box = $('#veProgress'), fill = $('#vepFill');
  if (!box) return;
  box.hidden = false;
  fill.style.width = Math.max(2, Math.min(100, pct)) + '%';
  if (line != null) $('#vepText').textContent = line;
  if (count != null) $('#vepCount').textContent = count;
}

/* مسار بديل: WebM (VP8 + Opus) — يعمل في كل المتصفحات التي تدعم WebCodecs */
async function veGenerateWebM(s, items, ctx, FPS, W, H) {
  const { Muxer, ArrayBufferTarget } = window.WebMMuxer;
  const muxer = new Muxer({
    target: new ArrayBufferTarget(),
    video: { codec: 'V_VP8', width: W, height: H, frameRate: FPS },
    audio: { codec: 'A_OPUS', sampleRate: 48000, numberOfChannels: 1 },
    firstTimestampBehavior: 'offset'
  });
  const actx = new AudioContext({ sampleRate: 48000 });
  const encA = new AudioEncoder({
    output: (chunk, meta) => muxer.addAudioChunk(chunk, meta),
    error: e => console.warn('opus', e)
  });
  encA.configure({ codec: 'opus', sampleRate: 48000, numberOfChannels: 1, bitrate: 64000 });
  let audioSec = 0;
  for (let k = 0; k < items.length; k++) {
    if (VE.abort) throw new Error('أُلغي');
    const it = items[k];
    veProgress(15 + ((k + 1) / items.length) * 25, 'ترميز التلاوة (Opus)…', `${ar(k + 1)}/${ar(items.length)}`);
    const buf = await (await fetch(it.audSrc)).arrayBuffer();
    it.buf = buf;
    const ab = await actx.decodeAudioData(buf);
    const chs = ab.numberOfChannels, n = ab.length;
    const f32 = new Float32Array(n);
    const c0 = ab.getChannelData(0), c1 = chs > 1 ? ab.getChannelData(1) : null;
    for (let i = 0; i < n; i++) f32[i] = c1 ? (c0[i] + c1[i]) * 0.5 : c0[i];
    const ad = new AudioData({ format: 'f32', sampleRate: ab.sampleRate, numberOfFrames: n,
      numberOfChannels: 1, timestamp: Math.round(audioSec * 1e6), data: f32 });
    encA.encode(ad); ad.close();
    it.dur = n / ab.sampleRate;
    it.frames = Math.max(1, Math.round(it.dur * FPS));
    audioSec += it.dur;
  }
  let vp8ok = false;
  try { vp8ok = (await VideoEncoder.isConfigSupported({ codec: 'vp8', width: 1280, height: 720, bitrate: 900000, framerate: FPS })).supported; } catch (e) { }
  const encV = new VideoEncoder({ output: (c, m) => muxer.addVideoChunk(c, m), error: e => console.warn('vp8', e) });
  encV.configure({ codec: vp8ok ? 'vp8' : 'vp09.00.10.08', width: W, height: H, bitrate: 900000, framerate: FPS });
  let ts = 0;
  for (let k = 0; k < items.length; k++) {
    if (VE.abort) throw new Error('أُلغي');
    const it = items[k];
    veProgress(45 + ((k + 1) / items.length) * 45, 'رسم إطارات الآيات…', `${ar(k + 1)}/${ar(items.length)}`);
    veDrawFrame(ctx, it.img, s, it.a);
    for (let f = 0; f < it.frames; f++) {
      const vf = new VideoFrame(ctx.canvas, { timestamp: Math.round((ts / FPS) * 1e6), duration: Math.round(1e6 / FPS) });
      encV.encode(vf, { keyFrame: f === 0 && k % 10 === 0 });
      vf.close(); ts++;
      if (encV.encodeQueueSize > 12) await new Promise(r => setTimeout(r, 6));
    }
    if (k % 5 === 0) await new Promise(r => setTimeout(r, 0));
  }
  veProgress(95, 'إنهاء الحفظ…', '');
  await encV.flush(); await encA.flush(); encV.close(); encA.close();
  try { actx.close(); } catch (e) { }
  muxer.finalize();
  const blob = new Blob([muxer.target.buffer], { type: 'video/webm' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = `سورة-${s.name}.webm`;
  document.body.appendChild(a); a.click(); a.remove();
  veProgress(100, `تم ✅ ${(blob.size / 1e6).toFixed(1)} MB — WebM بصوت Opus (يُشغَّل في المتصفح ومشغّلات الفيديو الحديثة).`, '');
  veRegister(s, url, 'webm', blob.size, items);
  toast(`تم توليد فيديو سورة ${s.name} (WebM)`);
  return true;
}

/* هل نعمل على خادم tools/serve.py يدعم الحفظ الدائم؟ */
function veCanSave() {
  return location.protocol === 'http:' || location.protocol === 'https:';
}

/* يحفظ الفيديو المولَّد في المشروع عبر /api/save-video */
async function veSaveToServer(n) {
  const m = VE.made[n];
  if (!m) { toast('لا يوجد فيديو مولَّد لهذه السورة'); return; }
  if (m.saved) { toast('محفوظ بالفعل في المشروع ✅'); return; }
  const btn = $('#vsSave');
  const old = btn && btn.textContent;
  if (btn) { btn.disabled = true; btn.textContent = '⏳ جارٍ الحفظ…'; }
  try {
    const blob = await (await fetch(m.url)).blob();
    const r = await fetch(`api/save-video?n=${n}&ext=${m.mode === 'webm' ? 'webm' : 'mp4'}`, {
      method: 'POST', headers: { 'Content-Type': blob.type || 'video/mp4' }, body: blob
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.ok) throw new Error(j.error || ('HTTP ' + r.status));
    m.saved = true;
    if (btn) { btn.textContent = '✅ محفوظ في المشروع'; btn.disabled = true; }
    toast(`حُفظ ${j.file} (${(j.size / 1e6).toFixed(1)} MB)${j.poster ? ' + بوستر' : ''}`);
    const sb = $('#vsSourceText');
    if (sb) sb.textContent = `محفوظ في المشروع ✅ ${j.file} • ${(j.size / 1e6).toFixed(1)} MB` +
      `${j.poster ? ' • مع بوستر' : ''} — صار فيديو دائمًا لهذه السورة`;
  } catch (e) {
    toast('تعذّر الحفظ على الخادم: ' + (e && e.message ? e.message : ''));
    if (btn) { btn.textContent = old || '💾 حفظ في المشروع'; btn.disabled = false; }
  }
}

/* يُسجّل الفيديو المولَّد كلقطة معروضة فورًا (مع بوستر من أول إطار) */
function veRegister(s, url, mode, size, items, showIt = true) {
  const old = VE.made[s.n];
  if (old && old.url) { try { URL.revokeObjectURL(old.url); } catch (e) { } }
  if (old && old.poster) { try { URL.revokeObjectURL(old.poster); } catch (e) { } }
  let poster = '';
  try {
    const c = document.createElement('canvas');
    c.width = 320; c.height = 180;
    const g = c.getContext('2d');
    const img = items && items[0] && items[0].img;
    if (img) {
      const r = Math.max(c.width / img.width, c.height / img.height);
      const dw = img.width * r, dh = img.height * r;
      g.drawImage(img, (c.width - dw) / 2, (c.height - dh) / 2, dw, dh);
      poster = c.toDataURL('image/jpeg', 0.7);
    }
  } catch (e) { }
  VE.made[s.n] = { url, mode, size, poster, at: Date.now() };
  if (showIt) { if (S.surah === s.n) renderVideo(); else goSurah(s.n, 'video'); }
  else renderVideo();
}

async function veGenerate() { return veGenerateFor(S.surah); }

/* يولّد فيديو سورة محددة (يُستخدم أيضًا في توليد السور الناقصة بالجملة) */
async function veGenerateFor(surahNo) {
  if (VE.busy) { toast('جارٍ التوليد بالفعل…'); return; }
  const s = D[surahNo - 1];
  if (!window.VideoEncoder || !window.isSecureContext) {
    toast('المتصفح لا يدعم توليد الفيديو (يتطلّب Chrome/Edge حديثًا عبر HTTPS)');
    return;
  }
  VE.busy = true; VE.abort = false;
  const btn = $('#veGenerate'), btn2 = $('#vsGenerate');
  [btn, btn2].forEach(b => { if (b) { b.disabled = true; b.dataset.label = b.textContent; b.textContent = '⏳ جارٍ التوليد…'; } });
  const t0 = performance.now();
  try {
    await veLoadMuxer();
    const ctx = veCtx().getContext('2d', { alpha: false });
    const FPS = 6, W = 1280, H = 720;

    // 1) جمع الصور + مدد الآيات
    const items = [];
    for (let k = 0; k < s.ayahs.length; k++) {
      const a = s.ayahs[k];
      const frameSrc = imgSrc(s, a.i);
      const audSrc = perAyahSrc(s, a.i);
      veProgress((k / s.ayahs.length) * 15, 'تحضير الصور والتلاوة…', `${ar(k + 1)}/${ar(s.count)}`);
      let img = null, dur = 0;
      try { img = await loadImage(frameSrc); } catch (e) { }
      try {
        const el = new Audio();
        el.preload = 'auto'; el.src = audSrc;
        dur = await new Promise((res, rej) => {
          el.onloadedmetadata = () => res(el.duration);
          el.onerror = () => rej(new Error('audio ' + audSrc));
          if (el.readyState >= 1 && el.duration) res(el.duration);
        });
      } catch (e) { }
      if (!img || !dur) continue;
      items.push({ a, img, audSrc, dur });
    }
    if (!items.length) throw new Error('لا توجد صور أو تلاوة لهذه السورة');

    // 2) الحاوية والصوت
    await veLoadMuxer();
    const { Muxer, ArrayBufferTarget } = window.Mp4Muxer;
    const muxer = new Muxer({
      target: new ArrayBufferTarget(),
      fastStart: 'in-memory',
      firstTimestampBehavior: 'offset',
      video: { codec: 'avc', width: W, height: H, frameRate: FPS },
      audio: { codec: 'aac', sampleRate: 44100, numberOfChannels: 1 }
    });

    // كشف دعم AAC، وإلا نُنزل الصوت كما هو (MP3) ونضعه في الحاوية كما هو
    let aacOk = false;
    try {
      const st = await AudioEncoder.isConfigSupported({ codec: 'mp4a.40.2', sampleRate: 44100, numberOfChannels: 1, bitrate: 64000 });
      aacOk = !!st.supported;
    } catch (e) { aacOk = false; }

    const actx = new AudioContext();
    const SR = actx.sampleRate;          // معدل الجهاز — نتجنّب إعادة التشكيل
    if (!aacOk) {                        // مسار WebM/Opus: صوت مدعوم في كل المتصفحات
      let opus = false;
      try { opus = (await AudioEncoder.isConfigSupported({ codec: 'opus', sampleRate: 48000, numberOfChannels: 1, bitrate: 64000 })).supported; } catch (e) { }
      if (!opus) throw new Error('المتصفح لا يدعم ترميز الصوت (AAC/Opus) — استخدم Chrome أو Edge حديثًا');
      await veLoadMuxerWebm();
      const done = await veGenerateWebM(s, items, ctx, FPS, W, H);
      VE.last = { mode: 'webm', items: items.map(i => ({ i: i.a.i, dur: +i.dur.toFixed(2), frames: i.frames })) };
      return done;
    }
    const encA = aacOk ? new AudioEncoder({
      output: (chunk, meta) => muxer.addAudioChunk(chunk, meta),
      error: e => { console.warn('audio enc', e); }
    }) : null;
    if (encA) encA.configure({ codec: 'mp4a.40.2', sampleRate: SR, numberOfChannels: 1, bitrate: 64000 });

    let frames = 0, audioSec = 0;
    for (let k = 0; k < items.length; k++) {
      if (VE.abort) throw new Error('أُلغي');
      const it = items[k];
      veProgress(15 + ((k + 1) / items.length) * 25, aacOk ? 'معالجة التلاوة…' : 'قراءة التلاوة…', `${ar(k + 1)}/${ar(items.length)}`);
      const buf = await (await fetch(it.audSrc)).arrayBuffer();
      it.buf = buf;                     // نحفظ المرجع حتى لا يُحرَّر قبل فكّ الترميز
      if (aacOk && encA) {
        const ab = await actx.decodeAudioData(buf);
        it.decSec = ab.duration;
        const chs = ab.numberOfChannels, n = ab.length;
        const f32 = new Float32Array(n);
        const c0 = ab.getChannelData(0), c1 = chs > 1 ? ab.getChannelData(1) : null;
        for (let i = 0; i < n; i++) f32[i] = c1 ? (c0[i] + c1[i]) * 0.5 : c0[i];
        const ad = new AudioData({
          format: 'f32', sampleRate: ab.sampleRate, numberOfFrames: n, numberOfChannels: 1,
          timestamp: Math.round(audioSec * 1e6), data: f32
        });
        encA.encode(ad); ad.close();
        it.dur = n / ab.sampleRate;
      }
      it.dur = it.decSec || it.dur;
      audioSec += it.dur;
      it.frames = Math.max(1, Math.round(it.dur * FPS));
      frames += it.frames;
    }

    // 3) الفيديو (H.264)
    const encV = new VideoEncoder({
      output: (chunk, meta) => muxer.addVideoChunk(chunk, meta),
      error: e => { throw e; }
    });
    const cfg = { codec: 'avc1.42001f', width: W, height: H, bitrate: 900000, framerate: FPS };
    const sup = await VideoEncoder.isConfigSupported(cfg);
    encV.configure(sup.supported ? cfg : { ...cfg, codec: 'avc1.4d001f' });
    let ts = 0;
    for (let k = 0; k < items.length; k++) {
      if (VE.abort) throw new Error('أُلغي');
      const it = items[k];
      veProgress(45 + (k / items.length) * 50, 'رسم إطارات الآيات…', `${ar(k + 1)}/${ar(items.length)}`);
      veDrawFrame(ctx, it.img, s, it.a);
      for (let f = 0; f < it.frames; f++) {
        const vf = new VideoFrame(ctx.canvas, { timestamp: Math.round((ts / FPS) * 1e6), duration: Math.round(1e6 / FPS) });
        encV.encode(vf, { keyFrame: f === 0 && k % 10 === 0 });
        vf.close();
        ts++;
        if (encV.encodeQueueSize > 12) await new Promise(r => setTimeout(r, 6));
      }
      if (k % 5 === 0) await new Promise(r => setTimeout(r, 0));
    }
    veProgress(97, 'إنهاء الحفظ…', '');
    await encV.flush();
    if (encA) { await encA.flush(); encA.close(); }
    encV.close(); try { actx.close(); } catch (e) { }
    muxer.finalize();

    if (!aacOk) toast('تنبيه: هذا المتصفح لا يرمّز AAC — سيُحفظ الفيديو بلا صوت. استخدم Chrome/Edge حديثًا للحصول على الصوت.');
    const blob = new Blob([muxer.target.buffer], { type: 'video/mp4' });
    const url = URL.createObjectURL(blob);
    const name = `سورة-${s.name}.mp4`;
    const dl = $('#veDownload') || (() => {
      const a = document.createElement('a'); a.id = 'veDownload'; a.style.display = 'none';
      document.body.appendChild(a); return a;
    })();
    dl.href = url; dl.download = name; dl.click();
    const secs = Math.round((performance.now() - t0) / 1000);
    veProgress(100, `تم ✅ ${(blob.size / 1e6).toFixed(1)} MB — ${secs} ثانية. حُفظ في التنزيلات.`, '');
    VE.last = { items: items.map(i => ({ i: i.a.i, dur: +i.dur.toFixed(2), dec: i.decSec ? +i.decSec.toFixed(2) : null, frames: i.frames })), audioSec: +audioSec.toFixed(2), frames };
    veRegister(s, url, 'mp4', blob.size, items);
    toast(`تم توليد فيديو سورة ${s.name} (${(blob.size / 1e6).toFixed(1)} MB)`);
  } catch (e) {
    veProgress(0, 'تعذّر التوليد: ' + (e && e.message ? e.message : e), '');
    toast('تعذّر توليد الفيديو — ' + (e && e.message ? e.message : ''));
  } finally {
    VE.busy = false;
    [btn, btn2].forEach(b => { if (b) { b.disabled = false; b.textContent = b.dataset.label || '🎬 توليد الفيديو'; } });
  }
}

$('#veGenerate') && ($('#veGenerate').onclick = veGenerate);
$('#vsGenerate') && ($('#vsGenerate').onclick = veGenerate);

/* يولّد كل السور التي لا فيديو لها (واحدة بعد الأخرى) */
async function veGenerateMissing() {
  const list = D.filter(x => !hasPlayableVideo(x)).map(x => x.n);
  if (!list.length) { toast('كل السور لها فيديو ✅'); return; }
  toast(`سيُولَّد ${ar(list.length)} فيديو — قد يطلب المتصفح السماح بتنزيلات متعددة`);
  for (let i = 0; i < list.length; i++) {
    const n = list[i];
    try {
      if (!hasPlayableVideo(D[n - 1])) await veGenerateFor(n);
      veProgress(100, `اكتملت ${ar(i + 1)} من ${ar(list.length)} — آخرها سورة ${D[n - 1].name}`, `${ar(i + 1)}/${ar(list.length)}`);
    } catch (e) { console.warn('فشل توليد', n, e); }
  }
  toast('انتهى توليد السور الناقصة');
  renderVideo();
}
$('#veGenerateAll') && ($('#veGenerateAll').onclick = veGenerateMissing);

document.addEventListener('keydown', e => {
  if (e.ctrlKey && e.shiftKey && (e.key === 'D' || e.key === 'd')) {
    e.preventDefault();
    setDemoNoVideo(!demoNoVideo());
  }
});
$('#vsSave') && ($('#vsSave').onclick = () => veSaveToServer(S.surah));
$('#vsSourceClear') && ($('#vsSourceClear').onclick = () => {
  const s = D[S.surah - 1], m = VE.made[s.n];
  if (m) {
    try { URL.revokeObjectURL(m.url); } catch (e) { }
    delete VE.made[s.n];
  }
  renderVideo();
  toast('عُدنا إلى فيديو المشروع');
});
