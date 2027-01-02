/* Field Hockey Insider homepage hero.
   Usage on the website: <div id="fhi-hero"></div><script src="https://fieldhockeyinsidernews-cell.github.io/fhi-bot/hero.js" defer></script>
   Edit the SLIDES list below to change the words, links or order.
   In a title, the words after <br> are highlighted on a second line; add oneline: true to keep them on the same line. */
(function () {
  'use strict';
  var mount = document.getElementById('fhi-hero');
  if (!mount || mount.dataset.ready) return;
  mount.dataset.ready = '1';

  var SITE = 'https://fieldhockeyinsider.co.uk';
  var WORD_START = Date.UTC(2026, 11, 24); // Hockey Word #1
  var wordNo = Math.max(1, Math.floor((Date.now() - WORD_START) / 86400000) + 1);

  var SLIDES = [
    { key: 'shots', tab: '5 FRAMES', theme: 'photo', kicker: '5 FRAMES \u00b7 THE GAME IN PICTURES',
      bg: SITE + '/wp-content/uploads/2026/12/7.jpg', bgfallback: SITE + '/wp-content/uploads/2026/12/9.jpg', bgpos: 'right 30%', link: SITE + '/5-shots-horsham-v-guernsey-lbg/',
      title: 'HORSHAM 1\u20130<br>GUERNSEY LBG', sub: 'Five of the best photos from the Women\u2019s Tier 2 Plate at Christ\u2019s Hospital, by Nick Evans.',
      cta: ['See the photos', SITE + '/5-shots-horsham-v-guernsey-lbg/'], cta2: ['All 5 Frames', SITE + '/category/5-shots/'],
      chips: [], art: 'none' },
    { key: 'five', tab: 'DAILY 5', theme: 'navy', kicker: 'EVERY MORNING',
      title: 'THE DAILY<br>5', oneline: true, sub: 'The five biggest stories in British hockey, from grassroots to GB. Read in two minutes, before your first coffee.',
      cta: ['Read the Daily 5', SITE + '/category/daily-five/'], cta2: ['Follow on Instagram', 'https://www.instagram.com/fieldhockeyinsider'],
      chips: ['5 stories', 'New every day', 'Always free'], art: 'five' },
    { key: 'opinion', tab: 'OPINION', theme: 'lime', kicker: 'HAVE YOUR SAY',
      title: 'HOT TAKES.<br>HONEST DEBATE.', sub: 'Big questions about where our game is heading. Agree, disagree or think we\u2019ve lost the plot? Join the conversation.',
      cta: ['Read the opinions', SITE + '/category/opinion/'], cta2: ['Send us yours', SITE + '/contact/'],
      chips: ['Club game', 'Big issues', 'Your voice'], art: 'quote' },
    { key: 'videos', tab: 'VIDEOS', theme: 'navy', kicker: 'WATCH \u00b7 GB \u00b7 PREMIER DIVISION',
      title: 'THE BEST<br>BITS', sub: 'GB and Premier Division highlights from the official channels, all in one place. Updated through the day.',
      cta: ['Watch the videos', SITE + '/videos/'], cta2: null,
      chips: ['GB', 'Pro League', 'Premier Division'], art: 'video' },
    { key: 'match', tab: 'MATCH CENTRE', theme: 'turf', kicker: 'FIXTURES \u00b7 RESULTS \u00b7 TABLES',
      title: 'FIND YOUR<br>CLUB', sub: 'Fixtures, results and league tables from hockey across the UK. Search by club, league or region, and star your own team.',
      cta: ['Open the Match Centre', SITE + '/match-centre-2/'], cta2: ['Submit a result', SITE + '/match-centre-2/'],
      chips: ['England', 'Scotland', 'Wales', 'Ulster'], art: 'score' },
    { key: 'games', tab: 'FUN & GAMES', theme: 'ink', kicker: 'PLAY TODAY',
      title: 'BEAT THE<br>KEEPER', sub: 'Guess today\u2019s Hockey Word in six tries, then take on the Penalty Stroke Challenge. Share your score and bragging rights.',
      cta: ['Play now', SITE + '/fun-games/'], cta2: null,
      chips: ['Hockey Word #' + wordNo, 'Penalty Strokes', 'New word daily'], art: 'word' },
    { key: 'dir', tab: 'DIRECTORY', theme: 'white', kicker: 'KIT \u00b7 TEAMWEAR \u00b7 SHOPS',
      title: 'THE HOCKEY<br>DIRECTORY', sub: 'Every stick brand, goalkeeping specialist, club teamwear supplier and UK hockey shop, with links and contact details in one place.',
      cta: ['Browse the directory', SITE + '/directory/'], cta2: ['Get listed free', SITE + '/contact/'],
      chips: ['40+ listings', 'Brands', 'Shops'], art: 'list' }
  ];

  // Anton once for the whole page (fonts don't load from inside a shadow root)
  if (!document.getElementById('fhi-hero-font')) {
    var f = document.createElement('style');
    f.id = 'fhi-hero-font';
    f.textContent = "@font-face{font-family:FHIAnton;font-display:swap;src:url(https://cdn.jsdelivr.net/npm/@fontsource/anton@5.3.1/files/anton-latin-400-normal.woff2) format('woff2')}" +
      "@font-face{font-family:FHIInter;font-weight:500;font-display:swap;src:url(https://cdn.jsdelivr.net/npm/@fontsource/inter@5.3.2/files/inter-latin-500-normal.woff2) format('woff2')}" +
      "@font-face{font-family:FHIInter;font-weight:800;font-display:swap;src:url(https://cdn.jsdelivr.net/npm/@fontsource/inter@5.3.2/files/inter-latin-800-normal.woff2) format('woff2')}" +
      "#fhi-hero{display:block;width:100%;min-height:480px}";
    document.head.appendChild(f);
  }

  // --fhi-bar / --fhi-bar-pad: room for the floating menu bar, set in WordPress Additional CSS (no effect when unset)
  var CSS = [
    ':host{all:initial;display:block;--ink:#0A0F1C;--navy:#111A2E;--turf:#1F5BFF;--ball:#D4FF3F;--muted:#9AA3B8;--body:#DCE1EC;font-family:FHIInter,Inter,system-ui,-apple-system,sans-serif}',
    '*{box-sizing:border-box}',
    '.hero{position:relative;overflow:hidden;height:calc(clamp(500px,40vw,620px) + var(--fhi-bar,0px));background:var(--ink);color:#fff;touch-action:pan-y;user-select:none}',
    '.slide{position:absolute;inset:0;opacity:0;visibility:hidden;transition:opacity .7s ease,visibility 0s linear .7s}',
    '.slide.on{opacity:1;visibility:visible;transition:opacity .7s ease}',
    '.slide.navy{background:radial-gradient(120% 90% at 85% 20%,#1b2a4d 0%,var(--navy) 45%,var(--ink) 100%)}',
    '.slide.lime{background:var(--ball);color:var(--ink)}',
    '.slide.turf{background:linear-gradient(135deg,#2a66ff 0%,var(--turf) 50%,#1543c4 100%)}',
    '.slide.ink{background:radial-gradient(100% 80% at 80% 60%,#16213d 0%,var(--ink) 70%)}',
    '.slide.white{background:#F4F6F9;color:var(--ink)}',
    '.pitch{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;opacity:.16}',
    '.lime .pitch,.white .pitch{opacity:.22}',
    '.wrap{position:relative;z-index:2;height:100%;max-width:1200px;margin:0 auto;padding:var(--fhi-bar-pad,0px) clamp(72px,7vw,96px) 86px;display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);align-items:center;gap:32px}',
    '.txt>*{opacity:0;transform:translateY(18px)}',
    '.on .txt>*{animation:rise .7s cubic-bezier(.2,.7,.2,1) forwards}',
    '.on .txt>*:nth-child(2){animation-delay:.08s}.on .txt>*:nth-child(3){animation-delay:.16s}.on .txt>*:nth-child(4){animation-delay:.24s}.on .txt>*:nth-child(5){animation-delay:.32s}',
    '@keyframes rise{to{opacity:1;transform:none}}',
    '.kicker{display:inline-block;font-weight:800;font-size:12px;letter-spacing:.22em;padding:7px 12px;border-radius:999px;background:var(--ball);color:var(--ink);margin-bottom:16px}',
    '.lime .kicker{background:var(--ink);color:var(--ball)}.turf .kicker{background:#fff;color:var(--turf)}.white .kicker{background:var(--turf);color:#fff}',
    'h2{font-family:FHIAnton,Anton,Impact,sans-serif;font-weight:400;font-size:clamp(44px,6.4vw,92px);line-height:.92;letter-spacing:.005em;margin:0 0 16px;color:inherit}',
    '.navy h2 .hl,.ink h2 .hl{color:var(--ball)}',
    'p{font-size:clamp(15px,1.35vw,18px);line-height:1.5;margin:0 0 20px;max-width:560px;color:var(--body);font-weight:500}',
    '.lime p,.white p{color:#2c3346}.turf p{color:#e6ecff}',
    '.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px}',
    '.chip{font-size:12px;font-weight:800;letter-spacing:.06em;padding:6px 11px;border-radius:8px;background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.16);color:#fff}',
    '.lime .chip,.white .chip{background:rgba(10,15,28,.07);border-color:rgba(10,15,28,.16);color:var(--ink)}',
    '.btns{display:flex;flex-wrap:wrap;gap:10px}',
    'a.btn{display:inline-flex;align-items:center;gap:8px;font:800 15px/1 FHIInter,Inter,system-ui,sans-serif;text-decoration:none;padding:15px 22px;border-radius:999px;transition:transform .15s ease,box-shadow .15s ease}',
    'a.btn:hover{transform:translateY(-2px);box-shadow:0 8px 22px rgba(0,0,0,.22)}',
    'a.btn:focus-visible,button:focus-visible{outline:3px solid #fff;outline-offset:3px}',
    '.lime a.btn:focus-visible,.white a.btn:focus-visible{outline-color:var(--ink)}',
    'a.p{background:var(--ball);color:var(--ink)}.lime a.p{background:var(--ink);color:var(--ball)}.turf a.p{background:#fff;color:var(--turf)}.white a.p{background:var(--turf);color:#fff}',
    'a.s{border:2px solid rgba(255,255,255,.45);color:#fff}.lime a.s,.white a.s{border-color:var(--ink);color:var(--ink)}',
    '.art{position:relative;height:100%;display:flex;align-items:center;justify-content:center}',
    '.art>*{opacity:0;transform:scale(.94)}.on .art>*{animation:pop .9s .2s cubic-bezier(.2,.7,.2,1) forwards}',
    '@keyframes pop{to{opacity:1;transform:none}}',
    /* 5 Shots: full-photo slide (newest 5 Shots post) */
    '.slide.photo{background:#0A0F1C}',
    '.bgp{position:absolute;inset:0;background-size:cover;background-repeat:no-repeat;transform:scale(1.04);transition:transform 8s ease-out}.on .bgp{transform:scale(1)}',
    '.bgp:after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(10,15,28,.92) 0%,rgba(10,15,28,.7) 38%,rgba(10,15,28,.1) 70%,rgba(10,15,28,0) 100%),linear-gradient(0deg,rgba(10,15,28,.75) 0%,rgba(10,15,28,0) 35%)}',
    '.photo h2 .hl{color:var(--ball)}',
    '.chips:empty{display:none}',
    '@media (max-width:820px){.bgp:after{background:linear-gradient(0deg,rgba(10,15,28,.92) 0%,rgba(10,15,28,.55) 55%,rgba(10,15,28,.35) 100%)}}',
    '@media (prefers-reduced-motion:reduce){.bgp,.on .bgp{transform:none;transition:none}}',
    /* Daily Five: stacked numbered cards */
    '.stack{display:grid;gap:10px;width:min(100%,360px)}',
    '.card{display:flex;align-items:center;gap:14px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.13);border-radius:14px;padding:12px 14px;backdrop-filter:blur(2px)}',
    '.card b{font:400 30px/1 FHIAnton,Anton,Impact,sans-serif;color:var(--ball);width:28px;text-align:center}',
    '.card i{display:block;height:9px;border-radius:5px;background:rgba(255,255,255,.28);flex:1}',
    '.card i+i{flex:.55;background:rgba(255,255,255,.14)}',
    '.card:nth-child(2){margin-left:18px}.card:nth-child(3){margin-left:36px}.card:nth-child(4){margin-left:18px}',
    /* Opinion: big quote */
    '.quote{font:400 clamp(180px,22vw,300px)/.7 FHIAnton,Anton,Impact,sans-serif;color:var(--ink);opacity:.92;transform-origin:center}',
    '.bubble{position:absolute;right:6%;bottom:22%;background:var(--ink);color:var(--ball);font:800 14px/1.2 FHIInter,Inter,sans-serif;letter-spacing:.08em;padding:12px 16px;border-radius:16px 16px 4px 16px}',
    '.bubble.b2{right:auto;left:8%;top:20%;bottom:auto;background:#fff;color:var(--ink);border-radius:16px 16px 16px 4px}',
    /* Videos: screen with the latest GB thumbnail */
    '.screen{position:relative;width:min(100%,440px);aspect-ratio:16/9;border-radius:18px;overflow:hidden;background:#111A2E center/cover no-repeat;box-shadow:0 20px 50px rgba(0,0,0,.35);border:3px solid rgba(255,255,255,.12)}',
    '.screen:after{content:"";position:absolute;inset:0;background:linear-gradient(transparent 45%,rgba(10,15,28,.85))}',
    '.screen .pb{position:absolute;left:50%;top:44%;width:72px;height:72px;margin:-36px 0 0 -36px;border-radius:50%;background:var(--ball);z-index:1;box-shadow:0 8px 24px rgba(0,0,0,.35)}',
    '.screen .pb:after{content:"";position:absolute;left:29px;top:22px;border-left:22px solid var(--ink);border-top:14px solid transparent;border-bottom:14px solid transparent}',
    '.screen .vt{position:absolute;left:16px;right:16px;bottom:14px;z-index:1;color:#fff;font:800 14px/1.3 FHIInter,Inter,sans-serif}',
    '.screen .vt small{display:block;color:var(--ball);font-size:11px;letter-spacing:.16em;margin-bottom:4px}',
    /* Match Centre: scoreboard */
    '.board{width:min(100%,380px);background:rgba(10,15,28,.86);border-radius:18px;padding:18px;box-shadow:0 20px 50px rgba(0,0,0,.25)}',
    '.board .hd{font:800 11px FHIInter,Inter,sans-serif;letter-spacing:.2em;color:var(--ball);margin-bottom:12px}',
    '.row{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:10px;padding:10px 0;border-top:1px solid rgba(255,255,255,.1)}',
    '.row span{height:9px;border-radius:5px;background:rgba(255,255,255,.3)}.row span:last-child{background:rgba(255,255,255,.18)}',
    '.row em{font:400 24px/1 FHIAnton,Anton,Impact,sans-serif;font-style:normal;color:#fff;min-width:64px;text-align:center}',
    '.row.star{background:var(--ball);border-radius:10px;padding:10px;border:0;margin:4px -10px}.row.star em{color:var(--ink)}.row.star span{background:rgba(10,15,28,.35)}',
    /* Games: word tiles */
    '.tiles{display:grid;grid-template-columns:repeat(5,clamp(44px,5vw,62px));gap:8px}',
    '.tile{aspect-ratio:1;border-radius:10px;display:flex;align-items:center;justify-content:center;font:400 clamp(24px,2.8vw,34px)/1 FHIAnton,Anton,Impact,sans-serif;color:#fff;background:#1b2540;border:2px solid #2a3557}',
    '.tile.g{background:var(--ball);border-color:var(--ball);color:var(--ink)}.tile.y{background:var(--turf);border-color:var(--turf)}',
    '.gamebox{display:grid;gap:16px;justify-items:center}',
    '.wn{font:800 12px FHIInter,Inter,sans-serif;letter-spacing:.2em;color:var(--muted)}',
    /* Directory: listing cards */
    '.dlist{display:grid;gap:10px;width:min(100%,380px)}',
    '.dl{display:flex;align-items:center;gap:12px;background:#fff;border-radius:14px;padding:12px 14px;box-shadow:0 8px 24px rgba(10,15,28,.08)}',
    '.dl .ic{width:38px;height:38px;border-radius:10px;background:var(--ink);display:flex;align-items:center;justify-content:center;font:400 18px FHIAnton,Anton,Impact,sans-serif;color:var(--ball);flex:none}',
    '.dl:nth-child(2) .ic{background:var(--turf);color:#fff}.dl:nth-child(3) .ic{background:var(--ball);color:var(--ink)}',
    '.dl .ln{flex:1;display:grid;gap:6px}.dl .ln i{display:block;height:9px;border-radius:5px;background:#d9dee8}.dl .ln i+i{width:60%;background:#eceff4}',
    '.dl .go{font:800 12px FHIInter,Inter,sans-serif;color:var(--turf);letter-spacing:.06em}',
    /* controls */
    '.nav{position:absolute;z-index:5;left:0;right:0;bottom:0;display:flex;justify-content:center;padding:0 clamp(12px,3vw,40px) 18px}',
    '.tabs{display:flex;gap:6px;background:rgba(10,15,28,.55);backdrop-filter:blur(8px);padding:6px;border-radius:999px;max-width:100%;overflow-x:auto;scrollbar-width:none}',
    '.tabs::-webkit-scrollbar{display:none}',
    '.tab{position:relative;overflow:hidden;flex:none;font:800 12px/1 FHIInter,Inter,system-ui,sans-serif;letter-spacing:.1em;color:#cfd6e6;background:transparent;border:0;border-radius:999px;padding:11px 14px;cursor:pointer}',
    '.tab:hover{color:#fff}',
    '.tab.on{color:var(--ink);background:#fff}',
    '.tab .bar{position:absolute;left:0;bottom:0;height:3px;width:0;background:var(--turf)}',
    '.tab.on .bar{animation:fill var(--dur) linear forwards}',
    '.paused .tab.on .bar{animation-play-state:paused}',
    '@keyframes fill{to{width:100%}}',
    '.arr{position:absolute;z-index:5;top:calc(50% - 43px);width:46px;height:46px;border-radius:50%;border:0;background:rgba(10,15,28,.5);color:#fff;font:800 20px/1 FHIInter,Inter,sans-serif;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:background .15s}',
    '.arr:hover{background:rgba(10,15,28,.8)}.arr.l{left:14px}.arr.r{right:14px}',
    '@media (max-width:820px){',
    '  .hero{height:auto;min-height:calc(560px + var(--fhi-bar,0px))}',
    '  .slide{position:absolute}',
    '  .wrap{grid-template-columns:1fr;align-content:center;padding:var(--fhi-bar-pad,34px) 20px 92px;gap:0}',
    '  .art{display:none}',
    '  .arr{display:none}',
    '  h2{font-size:clamp(44px,13vw,64px)}',
    '}',
    '@media (prefers-reduced-motion:reduce){.slide,.slide.on{transition:none}.on .txt>*,.on .art>*{animation:none;opacity:1;transform:none}.tab.on .bar{animation:none;width:100%}}'
  ].join('\n');
  function pitch() {
    return '<svg class="pitch" viewBox="0 0 1600 640" preserveAspectRatio="xMidYMid slice" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="3">' +
      '<rect x="40" y="40" width="1520" height="560" rx="4"/><line x1="800" y1="40" x2="800" y2="600"/><line x1="420" y1="40" x2="420" y2="600" stroke-dasharray="0"/><line x1="1180" y1="40" x2="1180" y2="600"/>' +
      '<path d="M40 170 A150 150 0 0 1 190 320 A150 150 0 0 1 40 470"/><path d="M1560 170 A150 150 0 0 0 1410 320 A150 150 0 0 0 1560 470"/>' +
      '<path d="M40 120 A200 200 0 0 1 240 320 A200 200 0 0 1 40 520" stroke-dasharray="14 14"/><path d="M1560 120 A200 200 0 0 0 1360 320 A200 200 0 0 0 1560 520" stroke-dasharray="14 14"/>' +
      '<circle cx="130" cy="320" r="5" fill="currentColor"/><circle cx="1470" cy="320" r="5" fill="currentColor"/></svg>';
  }

  function art(kind) {
    if (kind === 'five') {
      var c = '';
      for (var i = 1; i <= 5; i++) c += '<div class="card"><b>' + i + '</b><i></i><i></i></div>';
      return '<div class="stack" aria-hidden="true">' + c + '</div>';
    }
    if (kind === 'quote') return '<div aria-hidden="true" style="position:relative;width:100%;height:100%;display:flex;align-items:center;justify-content:center"><div class="quote">\u201C</div><div class="bubble">AGREE?</div><div class="bubble b2">DISAGREE?</div></div>';
    if (kind === 'score') return '<div class="board" aria-hidden="true"><div class="hd">TODAY\u2019S RESULTS</div>' +
      '<div class="row"><span></span><em>3 \u2013 2</em><span></span></div><div class="row star"><span></span><em>4 \u2013 1</em><span></span></div>' +
      '<div class="row"><span></span><em>1 \u2013 1</em><span></span></div><div class="row"><span></span><em>2 \u2013 0</em><span></span></div></div>';
    if (kind === 'word') return '<div class="gamebox" aria-hidden="true"><div class="wn">HOCKEY WORD #' + wordNo + '</div><div class="tiles">' +
      '<div class="tile">S</div><div class="tile y">T</div><div class="tile">I</div><div class="tile g">C</div><div class="tile">K</div>' +
      '<div class="tile g">?</div><div class="tile g">?</div><div class="tile"></div><div class="tile"></div><div class="tile"></div>' +
      '<div class="tile"></div><div class="tile"></div><div class="tile"></div><div class="tile"></div><div class="tile"></div></div></div>';
    if (kind === 'video') return '<div class="screen" id="vscreen" aria-hidden="true" style="background-image:url(https://i.ytimg.com/vi/cgtMcBoFmVs/hqdefault.jpg)"><span class="pb"></span><div class="vt"><small>LATEST</small><span id="vtitle">GB highlights</span></div></div>';
    if (kind === 'list') {
      var l = '', ic = ['B', 'GK', 'S'];
      for (var j = 0; j < 3; j++) l += '<div class="dl"><div class="ic">' + ic[j] + '</div><div class="ln"><i></i><i></i></div><div class="go">VISIT \u2192</div></div>';
      return '<div class="dlist" aria-hidden="true">' + l + '</div>';
    }
    return '';
  }

  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function ext(u) { return u.indexOf(SITE) === 0 ? '' : ' target="_blank" rel="noopener"'; }

  var DUR = 7000;
  var html = '<style>' + CSS + '</style><section class="hero" role="region" aria-roledescription="carousel" aria-label="Field Hockey Insider highlights" style="--dur:' + DUR + 'ms">';
  SLIDES.forEach(function (s, i) {
    var t = s.title.split('<br>');
    var title = esc(t[0]) + (t[1] ? (s.oneline ? '\u00a0' : '<br>') + '<span class="hl">' + esc(t[1]) + '</span>' : '');
    html += '<div class="slide ' + s.theme + (i === 0 ? ' on' : '') + '" role="group" aria-roledescription="slide" aria-label="' + (i + 1) + ' of ' + SLIDES.length + ': ' + esc(s.tab) + '"' + (i === 0 ? '' : ' aria-hidden="true"') + '>' + (s.bg ? '<div class="bgp" style="background-image:url(' + esc(s.bg) + ')' + (s.bgfallback ? ',url(' + esc(s.bgfallback) + ')' : '') + ';background-position:' + (s.bgpos || 'center') + '"></div>' : pitch()) +
      '<div class="wrap"><div class="txt"><span class="kicker">' + esc(s.kicker) + '</span><h2>' + title + '</h2><p>' + esc(s.sub) + '</p>' +
      '<div class="chips">' + s.chips.map(function (c) { return '<span class="chip">' + esc(c) + '</span>'; }).join('') + '</div>' +
      '<div class="btns"><a class="btn p" href="' + esc(s.cta[1]) + '"' + ext(s.cta[1]) + '>' + esc(s.cta[0]) + ' \u2192</a>' +
      (s.cta2 ? '<a class="btn s" href="' + esc(s.cta2[1]) + '"' + ext(s.cta2[1]) + '>' + esc(s.cta2[0]) + '</a>' : '') + '</div></div>' +
      '<div class="art">' + art(s.art) + '</div></div></div>';
  });
  html += '<button class="arr l" aria-label="Previous slide">\u2190</button><button class="arr r" aria-label="Next slide">\u2192</button>';
  html += '<div class="nav"><div class="tabs" role="tablist" aria-label="Choose a slide">' + SLIDES.map(function (s, i) {
    return '<button class="tab' + (i === 0 ? ' on' : '') + '" role="tab" aria-selected="' + (i === 0) + '">' + esc(s.tab) + '<span class="bar"></span></button>';
  }).join('') + '</div></div></section>';

  var root = mount.attachShadow ? mount.attachShadow({ mode: 'open' }) : mount;
  root.innerHTML = html;
  // 5 Shots slide: switch to the newest 5 Shots post when there is a newer one
  try {
    fetch(SITE + '/wp-json/wp/v2/categories?slug=5-shots').then(function (r) { return r.json(); }).then(function (c) {
      if (!c || !c[0]) return null;
      return fetch(SITE + '/wp-json/wp/v2/posts?per_page=1&categories=' + c[0].id).then(function (r) { return r.json(); });
    }).then(function (posts) {
      var p = posts && posts[0], s0 = SLIDES[0], el = root.querySelector('.slide.photo');
      if (!p || !el || p.link === s0.link) return;
      var d = new DOMParser().parseFromString((p.content && p.content.rendered) || '', 'text/html');
      var im = d.querySelector('img.fhi-hero') || d.querySelector('img'); if (!im) return;
      var txt = function (h) { var x = document.createElement('div'); x.innerHTML = h || ''; return (x.textContent || '').trim(); };
      var t = txt(p.title && p.title.rendered).replace(/^5 (?:Shots|Frames):\s*/i, ''), m = t.match(/^(.*?\d+\s*[\u2013-]\s*\d+)\s+(.+)$/);
      el.querySelector('.bgp').style.backgroundImage = 'url("' + im.getAttribute('src') + '")';
      el.querySelector('.bgp').style.backgroundPosition = 'center';
      el.querySelector('h2').innerHTML = m ? esc(m[1].toUpperCase()) + '<br><span class="hl">' + esc(m[2].toUpperCase()) + '</span>' : esc(t.toUpperCase());
      el.querySelector('p').textContent = txt(p.excerpt && p.excerpt.rendered).replace(/\s*Photos? by .*$/i, '');
      el.querySelector('a.btn.p').href = p.link;
    }).catch(function () {});
  } catch (e) {}
  // Videos slide: show the newest video from the Videos page feed
  try {
    fetch('https://fieldhockeyinsidernews-cell.github.io/fhi-bot/videos_hub.json?t=' + Math.floor(Date.now() / 600000))
      .then(function (r) { return r.json(); }).then(function (d) {
        var v = d && d.videos && d.videos[0], sc = root.querySelector('#vscreen'), vt = root.querySelector('#vtitle');
        if (!v || !/^[\w-]{11}$/.test(v.id) || !sc) return;
        sc.style.backgroundImage = 'url(https://i.ytimg.com/vi/' + v.id + '/hqdefault.jpg)';
        if (vt) vt.textContent = String(v.title || '').split(' | ').slice(0, 2).join(' | ');
      }).catch(function () {});
  } catch (e) {}

  var hero = root.querySelector('.hero');
  var slides = [].slice.call(root.querySelectorAll('.slide'));
  var tabs = [].slice.call(root.querySelectorAll('.tab'));
  var cur = 0, timer = null, paused = false;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function go(n, user) {
    n = (n + slides.length) % slides.length;
    if (n === cur) return;
    slides[cur].classList.remove('on'); slides[cur].setAttribute('aria-hidden', 'true');
    tabs[cur].classList.remove('on'); tabs[cur].setAttribute('aria-selected', 'false');
    cur = n;
    // restart the CSS animations on the new slide and tab
    void slides[cur].offsetWidth;
    slides[cur].classList.add('on'); slides[cur].removeAttribute('aria-hidden');
    tabs[cur].classList.add('on'); tabs[cur].setAttribute('aria-selected', 'true');
    if (user && tabs[cur].scrollIntoView) { try { tabs[cur].scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' }); } catch (e) {} }
    schedule();
  }
  function schedule() {
    clearTimeout(timer);
    if (paused || reduce) return;
    timer = setTimeout(function () { go(cur + 1); }, DUR);
  }
  function pause(p) {
    paused = p;
    hero.classList.toggle('paused', p);
    if (p) clearTimeout(timer); else schedule();
  }

  tabs.forEach(function (t, i) { t.addEventListener('click', function () { go(i, true); }); });
  root.querySelector('.arr.l').addEventListener('click', function () { go(cur - 1, true); });
  root.querySelector('.arr.r').addEventListener('click', function () { go(cur + 1, true); });
  hero.addEventListener('mouseenter', function () { pause(true); });
  hero.addEventListener('mouseleave', function () { pause(false); });
  hero.addEventListener('focusin', function () { pause(true); });
  hero.addEventListener('focusout', function (e) { if (!hero.contains(e.relatedTarget)) pause(false); });
  hero.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight') { go(cur + 1, true); e.preventDefault(); }
    if (e.key === 'ArrowLeft') { go(cur - 1, true); e.preventDefault(); }
  });

  // swipe on phones
  var x0 = null, y0 = null;
  hero.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
  hero.addEventListener('touchend', function (e) {
    if (x0 === null) return;
    var dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) go(cur + (dx < 0 ? 1 : -1), true);
    x0 = null;
  }, { passive: true });

  // don't rotate while the hero is off screen or the tab is hidden
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (en) { if (!hero.matches(':hover')) pause(!en[0].isIntersecting); }, { threshold: 0.25 }).observe(hero);
  }
  document.addEventListener('visibilitychange', function () { pause(document.hidden); });

  schedule();
})();
