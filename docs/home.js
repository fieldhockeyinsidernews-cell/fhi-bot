/* Field Hockey Insider homepage (everything below the hero).
   Usage on the website: <div id="fhi-home"></div><script src="https://fieldhockeyinsidernews-cell.github.io/fhi-bot/home.js" defer></script>
   - "Today's Daily Five" and the 15-second Reel update themselves from the bot's files every morning.
   - "Latest from FHI" reads the newest posts straight from WordPress.
   - "5 Shots" shows the photos from the newest post in the 5 Shots category.
   - "GB Highlights" loads the newest three GB men's/women's videos from videos.json, which the
     "GB videos" workflow refreshes from the England and GB Hockey YouTube channel. VIDEOS below is the fallback. */
(function () {
  'use strict';
  var mount = document.getElementById('fhi-home');
  if (!mount || mount.dataset.ready) return;
  mount.dataset.ready = '1';

  var SITE = 'https://fieldhockeyinsider.co.uk';
  var PAGES = 'https://fieldhockeyinsidernews-cell.github.io/fhi-bot';
  var VIDEOS = [
    { id: 'cgtMcBoFmVs', title: 'Epic shootout! Argentina v Great Britain, Game Two highlights', channel: 'England and GB Hockey', tag: 'MEN \u00b7 PRO LEAGUE' },
    { id: '1sjhzU_Qcrc', title: 'Argentina v Great Britain, Game One highlights', channel: 'England and GB Hockey', tag: 'MEN \u00b7 PRO LEAGUE' },
    { id: 'cJjlgkDFEZ8', title: 'Great Britain v China, Game Two highlights', channel: 'FIH', tag: 'WOMEN \u00b7 PRO LEAGUE' }
  ];

  if (!document.getElementById('fhi-hero-font')) {
    var f = document.createElement('style');
    f.id = 'fhi-hero-font';
    f.textContent = "@font-face{font-family:FHIAnton;font-display:swap;src:url(https://cdn.jsdelivr.net/npm/@fontsource/anton@5.3.1/files/anton-latin-400-normal.woff2) format('woff2')}" +
      "@font-face{font-family:FHIInter;font-weight:500;font-display:swap;src:url(https://cdn.jsdelivr.net/npm/@fontsource/inter@5.3.2/files/inter-latin-500-normal.woff2) format('woff2')}" +
      "@font-face{font-family:FHIInter;font-weight:800;font-display:swap;src:url(https://cdn.jsdelivr.net/npm/@fontsource/inter@5.3.2/files/inter-latin-800-normal.woff2) format('woff2')}";
    document.head.appendChild(f);
  }

  var CSS = [
    ':host{all:initial;display:block;--ink:#0A0F1C;--navy:#111A2E;--turf:#1F5BFF;--ball:#D4FF3F;--muted:#6B7385;--line:#E3E7EE;--card:#F4F6F9;font-family:FHIInter,Inter,system-ui,-apple-system,sans-serif;color:#2c3346}',
    '*{box-sizing:border-box}',
    'a{color:inherit;text-decoration:none}',
    '.in{max-width:1200px;margin:0 auto;padding:0 clamp(18px,4vw,40px)}',
    'section{padding:clamp(44px,6vw,72px) 0}',
    '.k{display:inline-block;font:800 12px/1 FHIInter,Inter,sans-serif;letter-spacing:.22em;color:var(--turf);margin-bottom:10px}',
    'h2{font:400 clamp(34px,4.6vw,56px)/1 FHIAnton,Anton,Impact,sans-serif;color:var(--ink);margin:0;letter-spacing:.005em}',
    'h3{font:400 clamp(20px,2vw,24px)/1.12 FHIAnton,Anton,Impact,sans-serif;color:var(--ink);margin:0;letter-spacing:.01em}',
    '.head{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:16px;margin-bottom:28px}',
    '.btn{display:inline-flex;align-items:center;gap:8px;font:800 14px/1 FHIInter,Inter,sans-serif;padding:13px 20px;border-radius:999px;transition:transform .15s ease,background .15s ease,color .15s ease}',
    '.btn:hover{transform:translateY(-2px)}',
    '.b1{background:var(--turf);color:#fff}.b1:hover{background:var(--ink)}',
    '.b2{border:2px solid var(--ink);color:var(--ink)}.b2:hover{background:var(--ink);color:#fff}',
    '.b3{background:var(--ball);color:var(--ink)}',
    'a:focus-visible,button:focus-visible{outline:3px solid var(--turf);outline-offset:3px}',

    /* Match Centre strip, full width, straight under the hero */
    '.mc{display:block;background:var(--ball);color:var(--ink)}',
    '.mc .in{display:flex;align-items:center;justify-content:center;gap:10px 26px;padding-top:14px;padding-bottom:14px}',
    '.mc b{font:400 clamp(28px,3.1vw,42px)/1.05 FHIAnton,Anton,Impact,sans-serif;letter-spacing:.01em;white-space:nowrap}',
    '.mc .t{font-size:18px;font-weight:500;line-height:1.35;text-wrap:balance}',
    '.mc .nf{flex:none;background:var(--turf);color:#fff;font:800 13px/1 FHIInter,Inter,sans-serif;letter-spacing:.12em;padding:8px 12px;border-radius:999px;white-space:nowrap}',
    '.mc .btn{background:var(--ink);color:#fff;white-space:nowrap;flex:none}.mc:hover .btn{background:var(--turf)}',
    '.mc:focus-visible{outline-offset:-5px}',
    '@media (max-width:1100px){.mc .t{display:none}}',
    '@media (max-width:720px){.mc .in{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:7px 14px;padding-top:13px;padding-bottom:13px}.mc .nf{justify-self:start;font-size:11px;padding:6px 10px}.mc b{white-space:normal;grid-column:1/3}.mc .t{display:block;font-size:15px;grid-column:1}.mc .btn{align-self:center;padding:12px 15px;font-size:13px}}',

    /* Brand strip: links to the Kit & Shops directory */
    '.brands{padding:0;background:#fff;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}',
    '.brands .bh{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px 20px;padding-top:26px}',
    '.brands h2{font-size:clamp(26px,2.8vw,34px)}',
    '.brands .pz{border:0;background:none;cursor:pointer;color:var(--muted);font:800 13px/1 FHIInter,Inter,sans-serif;padding:12px 4px}',
    '.brands .bv{display:block;overflow:hidden;padding:22px 0 20px}.brands .bv:focus-visible{outline-offset:-4px}',
    '.brands .bt{display:flex;width:max-content;animation:bs 70s linear infinite}',
    '.brands .bv:hover .bt,.brands .bv:focus-visible .bt,.brands.off .bt{animation-play-state:paused}',
    '.brands .bg{display:flex;align-items:center;flex:none}',
    '.brands .bi{display:flex;align-items:center;justify-content:center;height:52px;padding:0 clamp(20px,2.6vw,36px);font:400 27px/1 FHIAnton,Anton,Impact,sans-serif;color:var(--ink);white-space:nowrap}',
    '.brands .bi img{display:block;max-height:46px;max-width:150px;width:auto;height:auto}',
    '.brands .fn{font-size:13px;line-height:1.5;color:var(--muted);margin:0;padding-bottom:22px}',
    '@keyframes bs{to{transform:translateX(-50%)}}',
    '@media (prefers-reduced-motion:reduce){.brands .bt{animation:none;width:auto}.brands .bg{flex-wrap:wrap;justify-content:center;flex:1}.brands .bg+.bg,.brands .pz{display:none}}',

    /* intro */
    '.intro{padding:clamp(40px,5vw,60px) 0 0}',
    '.intro .grid{display:grid;grid-template-columns:1.25fr 1fr;gap:clamp(24px,4vw,56px);align-items:end}',
    '.intro h2{font-size:clamp(40px,5.4vw,70px);line-height:.95}',
    '.intro h2 span{color:var(--turf)}',
    '.intro p{font-size:17px;line-height:1.6;margin:16px 0 0;max-width:560px}',
    '.stats{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}',
    '.stat{background:var(--card);border-radius:14px;padding:16px 18px}',
    '.stat b{display:block;font:400 34px/1 FHIAnton,Anton,Impact,sans-serif;color:var(--ink)}',
    '.stat:nth-child(1){background:var(--ink)}.stat:nth-child(1) b{color:var(--ball)}.stat:nth-child(1) small{color:#c9d0de}',
    '.stat small{display:block;font-size:13px;font-weight:800;letter-spacing:.04em;color:var(--muted);margin-top:6px}',
    '.stat.free{background:var(--ball)}.stat.free small{color:#2c3346}',
    '.gkw{position:relative;padding-top:190px}.gkw .stats{position:relative;z-index:2}.gkd{position:absolute;left:50%;bottom:105px;width:250px;height:250px;margin-left:-125px;border-radius:50%;background:#111A2E;z-index:0}.gk{position:absolute;left:50%;bottom:48px;height:342px;width:auto;max-width:none;transform:translateX(-50%);z-index:1;pointer-events:none;filter:drop-shadow(0 10px 16px rgba(10,15,28,.3))}@media (max-width:720px){.gkw{padding-top:170px}.gkd{width:200px;height:200px;margin-left:-100px;bottom:95px}.gk{height:300px;bottom:40px}}',
    '.usp{list-style:none;margin:20px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 18px;max-width:560px}.usp li{display:flex;align-items:center;gap:10px;font:800 14px/1.3 FHIInter,Inter,sans-serif;color:var(--ink)}.usp b{flex:none;width:24px;height:24px;border-radius:50%;background:var(--ball);color:var(--ink);display:flex;align-items:center;justify-content:center;font-size:13px}',

    /* today's five */
    '.five .grid{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:clamp(20px,3vw,40px);align-items:start}',
    '.date{display:inline-block;font:800 12px/1 FHIInter,Inter,sans-serif;letter-spacing:.14em;background:var(--ink);color:var(--ball);padding:8px 12px;border-radius:999px;margin-left:10px;vertical-align:middle}',
    '.list{display:grid;gap:10px;counter-reset:n}',
    '.st{display:grid;grid-template-columns:56px minmax(0,1fr) auto;gap:16px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px 18px;transition:border-color .15s ease,box-shadow .15s ease,transform .15s ease}',
    'a.st:hover{border-color:var(--turf);box-shadow:0 10px 28px rgba(10,15,28,.08);transform:translateY(-2px)}',
    '.st .n{font:400 44px/1 FHIAnton,Anton,Impact,sans-serif;color:var(--turf);text-align:center}',
    '.st:first-child{background:var(--ink);border-color:var(--ink)}.st:first-child h3{color:#fff}.st:first-child .n{color:var(--ball)}.st:first-child .body{color:#c9d0de}.st:first-child .tg{color:var(--ball)}',
    '.tg{font:800 11px/1.2 FHIInter,Inter,sans-serif;letter-spacing:.14em;color:var(--turf);margin-bottom:6px;text-transform:uppercase}',
    '.body{font-size:14px;line-height:1.5;color:var(--muted);margin-top:6px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}',
    '.sx{min-width:92px;text-align:center;background:var(--card);border-radius:12px;padding:10px 8px}',
    '.st:first-child .sx{background:#1b2540}',
    '.sx b{display:block;font:400 28px/1 FHIAnton,Anton,Impact,sans-serif;color:var(--ink)}.sx b.lg{font-size:19px}',
    '.st:first-child .sx b{color:#fff}',
    '.sx small{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;font-size:10px;font-weight:800;letter-spacing:.06em;color:var(--muted);margin-top:4px;line-height:1.25;max-width:96px;text-transform:uppercase}',
    '.st:first-child .sx small{color:#9AA3B8}',
    '.reel{position:sticky;top:110px;background:var(--ink);border-radius:22px;padding:14px;color:#fff}',
    '.reel .rh{display:flex;justify-content:space-between;align-items:center;font:800 11px/1 FHIInter,Inter,sans-serif;letter-spacing:.16em;color:var(--ball);padding:4px 4px 12px}',
    '.reel .live{display:inline-flex;align-items:center;gap:6px;color:#fff}.reel .live:before{content:"";width:7px;height:7px;border-radius:50%;background:#ff3b3b}',
    '.vid{position:relative;border-radius:14px;overflow:hidden;aspect-ratio:9/16;background:#000}',
    '.vid video{width:100%;height:100%;object-fit:cover;display:block}',
    '.snd{position:absolute;right:10px;bottom:10px;border:0;border-radius:999px;background:rgba(10,15,28,.7);color:#fff;font:800 12px/1 FHIInter,Inter,sans-serif;padding:9px 12px;cursor:pointer}',
    '.reel .rf{display:grid;gap:8px;margin-top:12px}',
    '.reel .rf .btn{justify-content:center}',
    '.ctas{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}',
    '.skel{background:linear-gradient(90deg,#eef1f5,#f7f8fa,#eef1f5);background-size:200% 100%;animation:sh 1.2s linear infinite;border-radius:16px;height:96px}',
    '@keyframes sh{to{background-position:-200% 0}}',

    /* 5 shots */
    '.shots .mos{display:grid;grid-template-columns:2fr 1fr 1fr;grid-template-rows:repeat(2,minmax(0,1fr));gap:10px;aspect-ratio:16/8}',
    '.shots .mos a{position:relative;display:block;border-radius:14px;overflow:hidden;background:var(--navy)}',
    '.shots .mos a:first-child{grid-row:span 2}',
    '.shots .mos img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .3s ease}',
    '.shots .mos a:hover img{transform:scale(1.04)}',
    '.shots .mos a:focus-visible{outline:3px solid var(--turf);outline-offset:3px}',
    '.shots .mos .n{position:absolute;left:10px;top:10px;background:var(--ink);color:var(--ball);font:400 20px/1 FHIAnton,Anton,Impact,sans-serif;padding:6px 10px 5px;border-radius:8px}',
    '.shots .cap{display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px 20px;align-items:baseline;margin-top:16px}',
    '.shots .cap h3{margin:0;font:400 26px/1.1 FHIAnton,Anton,Impact,sans-serif;color:var(--ink);text-transform:uppercase}',
    '.shots .cap small{font-size:14px;color:var(--muted)}',
    '.shots .get{margin:14px 0 0;font-size:15px}.shots .get a{color:var(--turf);font-weight:800}',
    '@media (max-width:720px){.shots .mos{grid-template-columns:1fr 1fr;grid-template-rows:none;aspect-ratio:auto}.shots .mos a{aspect-ratio:1}.shots .mos a:first-child{grid-column:span 2;grid-row:auto;aspect-ratio:16/10}}',
    /* latest */
    '.latest{background:var(--card)}',
    '.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}',
    '.cd{display:flex;flex-direction:column;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 1px 0 rgba(10,15,28,.04);transition:transform .15s ease,box-shadow .15s ease}',
    '.cd:hover{transform:translateY(-3px);box-shadow:0 14px 30px rgba(10,15,28,.1)}',
    '.cd .im{aspect-ratio:16/9;background:var(--ink) center/cover no-repeat}',
    '.cd .tx{padding:16px 16px 18px;display:flex;flex-direction:column;gap:8px;flex:1}',
    '.chip{align-self:flex-start;font:800 10px/1 FHIInter,Inter,sans-serif;letter-spacing:.14em;padding:6px 9px;border-radius:6px;background:var(--ink);color:var(--ball);text-transform:uppercase}',
    '.chip.op{background:var(--ball);color:var(--ink)}',
    '.chip.nw{background:#fff;color:var(--ink);box-shadow:inset 0 0 0 1px #D5DBE6}',
    '.cd .im.nw{box-shadow:inset 0 0 0 1px #E3E7EE;background-color:#fff}',
    '.cd h3{font-size:19px}',
    '.cd p{font-size:13px;line-height:1.5;color:var(--muted);margin:0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}',
    '.cd time{margin-top:auto;font-size:12px;font-weight:800;color:#9aa1b0;letter-spacing:.04em}',

    /* watch */
    '.watch{background:var(--ink);color:#c9d0de}',
    '.watch h2{color:#fff}.watch .k{color:var(--ball)}',
    '.watch .grid{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:clamp(16px,2.5vw,28px);align-items:start}',
    '.player{position:relative;aspect-ratio:16/9;border-radius:18px;overflow:hidden;background:#000 center/cover no-repeat;cursor:pointer}',
    '.player iframe{position:absolute;inset:0;width:100%;height:100%;border:0}',
    '.player .ov{position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,15,28,0) 45%,rgba(10,15,28,.92) 100%);display:flex;flex-direction:column;justify-content:flex-end;padding:clamp(16px,2.4vw,26px)}',
    '.play{position:absolute;left:50%;top:44%;transform:translate(-50%,-50%);width:78px;height:78px;border-radius:50%;background:var(--ball);display:flex;align-items:center;justify-content:center;box-shadow:0 10px 40px rgba(0,0,0,.4);transition:transform .15s ease}',
    '.player:hover .play{transform:translate(-50%,-50%) scale(1.06)}',
    '.play:after{content:"";margin-left:6px;border-left:24px solid var(--ink);border-top:15px solid transparent;border-bottom:15px solid transparent}',
    '.player h3{color:#fff;font-size:clamp(22px,2.4vw,30px)}',
    '.meta{font:800 11px/1 FHIInter,Inter,sans-serif;letter-spacing:.14em;color:var(--ball);margin-bottom:8px}',
    '.by{font-size:13px;color:#9AA3B8;margin-top:8px}',
    '.pl{display:grid;gap:10px}',
    '.it{display:grid;grid-template-columns:132px minmax(0,1fr);gap:12px;align-items:center;padding:8px;border-radius:14px;border:1px solid rgba(255,255,255,.08);background:rgba(255,255,255,.03);cursor:pointer;text-align:left;color:inherit;font:inherit;width:100%}',
    '.it:hover{border-color:rgba(212,255,63,.5)}',
    '.it.on{border-color:var(--ball);background:rgba(212,255,63,.07)}',
    '.it .th{position:relative;aspect-ratio:16/9;border-radius:10px;background:#000 center/cover no-repeat}',
    '.it .th:after{content:"";position:absolute;left:50%;top:50%;transform:translate(-40%,-50%);border-left:14px solid #fff;border-top:9px solid transparent;border-bottom:9px solid transparent;opacity:.9}',
    '.it h4{margin:0;font:800 14px/1.35 FHIInter,Inter,sans-serif;color:#fff}',
    '.it small{display:block;font-size:11px;font-weight:800;letter-spacing:.1em;color:var(--ball);margin-bottom:5px}',
    '.it.on small:after{content:" \u00b7 NOW PLAYING";color:#fff}',
    '.yt{margin-top:14px;font-size:13px}',
    '.yt a{color:var(--ball);font-weight:800}',

    /* join */
    '.join .grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}',
    '.tile{display:flex;flex-direction:column;gap:10px;border:2px solid var(--line);border-radius:18px;padding:22px;transition:border-color .15s ease,transform .15s ease}',
    '.tile:hover{border-color:var(--turf);transform:translateY(-3px)}',
    '.tile .ic{width:44px;height:44px;border-radius:12px;display:flex;align-items:center;justify-content:center;font:400 20px/1 FHIAnton,Anton,Impact,sans-serif;background:var(--ink);color:var(--ball)}',
    '.tile:nth-child(2) .ic{background:var(--turf);color:#fff}.tile:nth-child(3) .ic{background:var(--ball);color:var(--ink)}.tile:nth-child(4) .ic{background:var(--card);color:var(--ink)}',
    '.tile p{margin:0;font-size:14px;line-height:1.5;color:var(--muted)}',
    '.tile .go{margin-top:auto;font:800 13px/1 FHIInter,Inter,sans-serif;color:var(--turf)}',
    '.band{margin-top:28px;background:var(--ball);border-radius:22px;padding:clamp(22px,3vw,34px);display:flex;flex-wrap:wrap;gap:18px;align-items:center;justify-content:space-between}',
    '.band h3{font-size:clamp(26px,3vw,38px)}',
    '.band p{margin:6px 0 0;color:#2c3346;font-size:15px}',
    '.band .b1{background:var(--ink)}.band .b2{border-color:var(--ink)}',
    '.su{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 0;max-width:520px}.su input{flex:1 1 220px;font:16px Inter,Arial,sans-serif;padding:12px 16px;border:2px solid var(--ink);border-radius:999px;background:#fff;color:var(--ink);min-height:48px}.su button{font:800 15px Inter,Arial,sans-serif;padding:12px 22px;border:0;border-radius:999px;background:var(--ink);color:var(--ball);cursor:pointer;min-height:48px}.su .fine{flex-basis:100%;margin:2px 0 0;font-size:12.5px;color:#2c3346}.su .fine a{color:var(--ink);font-weight:700}',
    '.spl{text-decoration:underline;text-decoration-color:var(--turf);text-decoration-thickness:2px;text-underline-offset:3px}.spl:hover{color:var(--turf)}',
    '.pline{margin:14px 6px 0;font-size:14px;color:var(--muted)}.pline a{color:var(--turf);font-weight:800}',

    '@media (max-width:980px){.cards{grid-template-columns:repeat(2,1fr)}.join .grid{grid-template-columns:repeat(2,1fr)}.watch .grid{grid-template-columns:1fr}.five .grid{grid-template-columns:1fr}.reel{position:static;max-width:340px}}',
    '@media (max-width:720px){.intro .grid{grid-template-columns:1fr}.st{grid-template-columns:40px minmax(0,1fr);padding:14px}.st .n{font-size:34px}.sx{grid-column:2;justify-self:start;display:flex;gap:8px;align-items:baseline;min-width:0;padding:6px 10px}.sx small{max-width:none;margin:0}.sx b{font-size:20px}.it{grid-template-columns:112px minmax(0,1fr)}}',
    '@media (max-width:520px){.cards,.join .grid{grid-template-columns:1fr}.cd{flex-direction:row}.cd .im{width:112px;flex:none;aspect-ratio:auto}.cd .tx{padding:12px 14px}.cd p{-webkit-line-clamp:2}.cd h3{font-size:17px}.reel{max-width:300px;margin:0 auto}.date{margin:8px 0 0}}',
    '@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}'
  ].join('\n');
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function strip(h) { var d = document.createElement('div'); d.innerHTML = h || ''; return (d.textContent || '').replace(/\s+/g, ' ').trim(); }
  var SMALL = { a: 1, an: 1, and: 1, at: 1, 'for': 1, 'in': 1, of: 1, the: 1, to: 1, v: 1, vs: 1, 'with': 1, by: 1, as: 1, on: 1 };
  var ACR = { GB: 1, EHL: 1, FIH: 1, UK: 1, IOC: 1, LA28: 1, NI: 1, BUCS: 1, TV: 1, U13: 1, U14: 1, U15: 1, U16: 1, U18: 1, U21: 1 };
  function tc(s) {
    return String(s).split(/\s+/).map(function (w, i) {
      var core = w.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
      if (ACR[core] || /\d/.test(core)) return w.toUpperCase().replace(/(\d)S\b/g, '$1s').replace(/'S\b/g, "'s").replace(/\u2019S\b/g, '\u2019s');
      var pm = w.match(/^([A-Z]{2,3})['\u2019]S([^A-Za-z]*)$/);
      if (pm && !{IT:1,HE:1,SHE:1,LET:1,WHO:1,ONE:1}[pm[1]]) return pm[1] + w.slice(pm[1].length, pm[1].length + 1) + 's' + pm[2];
      var l = w.toLowerCase();
      if (i && SMALL[l]) return l;
      return l.charAt(0).toUpperCase() + l.slice(1);
    }).join(' ');
  }
  function ago(iso) {
    var d = new Date(iso);
    return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
  }
  var thumb = function (id, hq) { return 'https://i.ytimg.com/vi/' + id + '/' + (hq ? 'maxresdefault' : 'mqdefault') + '.jpg'; };

  // Brands in the directory, same order as the page. Add logo: 'file.svg' (in docs/brands/) to show a logo instead of the name.
  var BRANDS = [
    { name: 'adidas Hockey' }, { name: 'Byte Hockey' }, { name: 'Grays' }, { name: 'Gryphon' }, { name: 'Kookaburra' },
    { name: 'Mercian' }, { name: 'Osaka' }, { name: 'Ritual Hockey' }, { name: 'STX' }, { name: 'The Indian Maharadja' },
    { name: 'TK Hockey' }, { name: 'Y1' }, { name: 'Balling Hockey' }, { name: 'Mazon' }, { name: 'Naked Hockey' },
    { name: 'Longstreth' }, { name: 'JDH' }, { name: 'Dita' }, { name: 'OBO' }
  ];
  function brandRow() {
    return '<div class="bg" aria-hidden="true">' + BRANDS.map(function (b) {
      return '<span class="bi">' + (b.logo ? '<img src="' + PAGES + '/brands/' + b.logo + '" alt="">' : esc(b.name)) + '</span>';
    }).join('') + '</div>';
  }

  var html = '<style>' + CSS + '</style>' +
    // MATCH CENTRE STRIP
    '<a class="mc" href="' + SITE + '/match-centre-2/"><div class="in"><span class="nf">NEW FEATURE</span><b>DO YOU PLAY IN ENGLAND?</b>' +
    '<span class="t">Look up your fixtures, results and table.</span><span class="btn">Find your team \u2192</span></div></a>' +
    // INTRO
    '<section class="intro"><div class="in"><div class="grid"><div>' +
    '<span class="k">WELCOME TO FHI</span>' +
    '<h2>BRITISH HOCKEY.<br>FIVE STORIES.<br><span>EVERY MORNING.</span></h2>' +
    '<p>Insights, stories, opinions and the five biggest stories in British hockey, from grassroots to GB. Independent and UK-first.</p>' +
    '<ul class="usp"><li><b>\u2713</b>Always free</li><li><b>\u2713</b>No subscription</li><li><b>\u2713</b><a class="spl" href="' + SITE + '/partner-with-fhi/">Sponsors pay so you don\u2019t</a></li><li><b>\u2713</b>Updated every day</li><li><b>\u2713</b>UK based, UK focused</li><li><b>\u2713</b>Grassroots to international</li></ul>' +
    '</div><div class="gkw"><span class="gkd" aria-hidden="true"></span><img class="gk" src="https://fieldhockeyinsidernews-cell.github.io/fhi-bot/goalie2.svg" alt="" loading="lazy"><div class="stats">' +
    '<div class="stat"><b>5</b><small>Stories every day</small></div>' +
    '<div class="stat"><b>08:00</b><small>Daily drop</small></div>' +
    '<div class="stat free"><b>\u00a30</b><small>To read anything on FHI</small></div>' +
    '<div class="stat"><b>15s</b><small>Daily video round-up</small></div></div>' +
    '</div></div></div></section>' +
    // TODAY'S FIVE
    '<section class="five"><div class="in">' +
    '<div class="head"><div><span class="k">TODAY\u2019S DAILY 5</span><h2>THE FIVE BIGGEST STORIES<span class="date" id="dl"></span></h2></div>' +
    '<a class="btn b2" href="' + SITE + '/category/daily-five/">Every Daily 5 \u2192</a></div>' +
    '<div class="grid"><div><div class="list" id="list">' + new Array(6).join('<div class="skel"></div>') + '</div>' +
    '<div class="ctas" id="ctas"></div></div>' +
    '<aside class="reel" id="reel" hidden><div class="rh"><span>TODAY IN 15 SECONDS</span><span class="live">REEL</span></div>' +
    '<div class="vid"><video id="rv" muted loop playsinline preload="metadata"></video><button class="snd" id="snd" aria-label="Turn sound on">\u266A Sound on</button></div>' +
    '<div class="rf"><a class="btn b3" href="https://www.instagram.com/fieldhockeyinsider" target="_blank" rel="noopener">Follow on Instagram</a></div></aside>' +
    '</div></div></section>' +
    // BRAND STRIP
    '<section class="brands" id="brands" aria-label="Hockey brands in our directory"><div class="in bh"><h2>FIND YOUR KIT</h2>' +
    '<button class="pz" id="bpz" type="button">Pause</button></div>' +
    '<a class="bv" href="' + SITE + '/directory/#brands" aria-label="See every hockey brand in our Kit and Shops directory"><div class="bt">' + brandRow() + brandRow() + '</div></a>' +
    '<div class="in"><p class="fn">Brands listed in our free, independent directory. They don\u2019t sponsor or endorse FHI.</p></div></section>' +
    // LATEST
    '<section class="latest"><div class="in">' +
    '<div class="head"><div><span class="k">LATEST FROM FHI</span><h2>NEWS &amp; OPINION</h2></div>' +
    '<div class="ctas" style="margin:0"><a class="btn b1" href="' + SITE + '/category/news/">Read the news \u2192</a><a class="btn b2" href="' + SITE + '/category/opinion/">Read the opinions \u2192</a></div></div>' +
    '<div class="cards" id="cards">' + new Array(5).join('<div class="skel" style="height:300px"></div>') + '</div>' +
    '</div></section>' +
    // 5 SHOTS (photos from the newest 5 Shots post; stays hidden until there is one)
    '<section class="shots" id="shots" hidden><div class="in">' +
    '<div class="head"><div><span class="k">5 FRAMES</span><h2>THE GAME IN PICTURES</h2></div>' +
    '<a class="btn b1" href="' + SITE + '/category/5-shots/">All 5 Frames \u2192</a></div>' +
    '<div class="mos" id="mos"></div>' +
    '<div class="cap"><h3 id="sht"></h3><small id="shc"></small></div>' +
    '<p class="get">Shoot UK hockey? <a href="' + SITE + '/contact/">Send us your best photos and get featured \u2192</a></p>' +
    '</div></section>' +
    // WATCH
    '<section class="watch"><div class="in">' +
    '<div class="head"><div><span class="k">WATCH</span><h2>GB HIGHLIGHTS</h2></div><a class="btn b3" href="' + SITE + '/videos/">All videos \u2192</a></div>' +
    '<div class="grid"><div><div class="player" id="pv" role="button" tabindex="0" aria-label="Play video"></div></div>' +
    '<div><div class="pl" id="pl"></div><p class="yt"><a id="ytl" href="#" target="_blank" rel="noopener">Watch on YouTube \u2192</a></p></div></div>' +
    '</div></section>' +
    // JOIN
    '<section class="join"><div class="in">' +
    '<div class="head"><div><span class="k">GET INVOLVED</span><h2>BUILT WITH THE HOCKEY FAMILY</h2></div></div>' +
    '<div class="grid">' +
    '<a class="tile" href="' + SITE + '/match-centre-2/"><span class="ic">3-2</span><h3>Submit a result</h3><p>Send us your club\u2019s score and we\u2019ll get it onto the Match Centre.</p><span class="go">Open the Match Centre \u2192</span></a>' +
    '<a class="tile" href="' + SITE + '/contact/"><span class="ic">!</span><h3>Send us a story</h3><p>A cup run, a milestone, a comeback. The best stories aren\u2019t always in the Premier Division.</p><span class="go">Get in touch \u2192</span></a>' +
    '<a class="tile" href="' + SITE + '/fun-games/"><span class="ic">?</span><h3>Play today\u2019s games</h3><p>Guess the daily Hockey Word, then try to beat the keeper in the Penalty Stroke Challenge.</p><span class="go">Play now \u2192</span></a>' +
    '<a class="tile" href="' + SITE + '/directory/"><span class="ic">A-Z</span><h3>Find kit &amp; shops</h3><p>Every stick brand, keeper specialist, teamwear supplier and UK hockey shop.</p><span class="go">Open the directory \u2192</span></a>' +
    '</div>' +
    '<div class="band"><div><h3>NEVER MISS THE DAILY 5</h3><p>Five stories, every morning at 08:00. Our email edition launches soon: sign up now and get it from day one.</p>' +
    '<form class="fhi-su su" action="https://app.kit.com/forms/10394208/subscriptions" method="post"><input type="email" name="email_address" required placeholder="Your email address" aria-label="Your email address"><button type="submit">Get it by email</button>' +
    '<p class="fine">Free. Unsubscribe any time. For ages 13+. See our <a href="' + SITE + '/privacy-policy/">Privacy Policy</a>.</p></form></div>' +
    '<div class="ctas" style="margin:0"><a class="btn b1" href="https://www.instagram.com/fieldhockeyinsider" target="_blank" rel="noopener">Follow on Instagram</a>' +
    '<a class="btn b2" href="https://www.tiktok.com/@fieldhockeyinsider" target="_blank" rel="noopener">Follow on TikTok</a></div></div>' +
    '<p class="pline">Run a hockey brand, shop or club? <a href="' + SITE + '/partner-with-fhi/">Partner with FHI \u2192</a></p>' +
    '</div></section>';

  var root = mount.attachShadow ? mount.attachShadow({ mode: 'open' }) : mount;
  root.innerHTML = html;
  var $ = function (id) { return root.getElementById ? root.getElementById(id) : root.querySelector('#' + id); };

  $('bpz').addEventListener('click', function () {
    this.textContent = $('brands').classList.toggle('off') ? 'Play' : 'Pause';
  });

  // ---------- Email sign-up (Kit, double opt-in) ----------
  [].forEach.call(root.querySelectorAll('form.fhi-su'), function (f) {
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var b = f.querySelector('button'); b.disabled = true; b.textContent = 'Signing you up\u2026';
      fetch(f.action, { method: 'POST', body: new FormData(f), headers: { Accept: 'application/json' } })
        .then(function (r) { if (!r.ok) throw new Error(r.status); })
        .then(function () { f.innerHTML = '<p style="font-weight:800;margin:6px 0 0">Nearly there! Check your inbox and tap the button in our email to confirm.</p>'; })
        .catch(function () { f.submit(); });
    });
  });

  // ---------- Today's Daily Five (from the bot's files) ----------
  function bust() { return '?t=' + Math.floor(Date.now() / 600000); } // refresh every 10 minutes
  fetch(PAGES + '/latest.json' + bust()).then(function (r) { return r.json(); }).then(function (latest) {
    var day = latest.date;
    $('dl').textContent = latest.label || day;
    return fetch(PAGES + '/posts/' + day + '/post.json' + bust()).then(function (r) { return r.json(); }).then(function (post) {
      var link = post.wp_link || (SITE + '/category/daily-five/');
      $('list').innerHTML = (post.stories || []).slice(0, 5).map(function (s, i) {
        return '<a class="st" href="' + esc(link) + '"><span class="n">' + (i + 1) + '</span>' +
          '<div><div class="tg">' + esc(s.tag) + '</div><h3>' + esc(tc(s.headline)) + '</h3><div class="body">' + esc(s.body) + '</div></div>' +
          (s.stat ? '<div class="sx"><b' + (String(s.stat).length > 5 ? ' class="lg"' : '') + '>' + esc(s.stat) + '</b><small>' + esc(s.stat_label) + '</small></div>' : '') + '</a>';
      }).join('');
      $('ctas').innerHTML = '<a class="btn b1" href="' + esc(link) + '">Read today\u2019s full Daily 5 \u2192</a>';
      if (latest.reel) {
        var v = $('rv');
        v.poster = PAGES + '/posts/' + day + '/reel_cover.jpg';
        v.src = PAGES + '/posts/' + day + '/' + latest.reel;
        $('reel').hidden = false;
        if ('IntersectionObserver' in window) {
          new IntersectionObserver(function (en) { if (en[0].isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () {}); } else v.pause(); }, { threshold: 0.4 }).observe(v);
        }
        $('snd').addEventListener('click', function () {
          v.muted = !v.muted;
          if (!v.muted) { v.currentTime = 0; v.play(); }
          this.textContent = v.muted ? '\u266A Sound on' : 'Sound off';
          this.setAttribute('aria-label', v.muted ? 'Turn sound on' : 'Turn sound off');
        });
      }
    });
  }).catch(function () {
    $('list').innerHTML = '<a class="st" href="' + SITE + '/category/daily-five/"><span class="n">5</span><div><h3>Read the latest Daily 5</h3><div class="body">The five biggest stories in British hockey, every morning.</div></div></a>';
  });

  // ---------- Latest posts (from WordPress) ----------
  fetch(SITE + '/wp-json/wp/v2/posts?per_page=4&_embed=1').then(function (r) { return r.json(); }).then(function (posts) {
    $('cards').innerHTML = posts.map(function (p) {
      var em = p._embedded || {};
      var img = em['wp:featuredmedia'] && em['wp:featuredmedia'][0] ? (em['wp:featuredmedia'][0].media_details && em['wp:featuredmedia'][0].media_details.sizes && em['wp:featuredmedia'][0].media_details.sizes.medium_large ? em['wp:featuredmedia'][0].media_details.sizes.medium_large.source_url : em['wp:featuredmedia'][0].source_url) : '';
      var cat = em['wp:term'] && em['wp:term'][0] && em['wp:term'][0][0] ? strip(em['wp:term'][0][0].name) : 'News';
      var cls = /opinion/i.test(cat) ? ' op' : (/^news$/i.test(cat) ? ' nw' : '');
      var title = strip(p.title && p.title.rendered).replace(/\s*\|\s*The Daily (?:Five|5).*$/, '');
      return '<a class="cd" href="' + esc(p.link) + '"><div class="im' + cls + '"' + (img ? ' style="background-image:url(\'' + esc(img) + '\')"' : '') + '></div>' +
        '<div class="tx"><span class="chip' + cls + '">' + esc(cat) + '</span><h3>' + esc(title) + '</h3>' +
        '<p>' + esc(strip(p.excerpt && p.excerpt.rendered)) + '</p><time>' + esc(ago(p.date)) + '</time></div></a>';
    }).join('');
  }).catch(function () {
    $('cards').innerHTML = '<p>See the latest on our <a style="color:#1F5BFF;font-weight:800" href="' + SITE + '/category/daily-five/">news page</a>.</p>';
  });

  // ---------- 5 Shots (photos from the newest post in the 5 Shots category) ----------
  fetch(SITE + '/wp-json/wp/v2/categories?slug=5-shots').then(function (r) { return r.json(); }).then(function (c) {
    if (!c || !c[0]) return null;
    return fetch(SITE + '/wp-json/wp/v2/posts?per_page=1&categories=' + c[0].id).then(function (r) { return r.json(); });
  }).then(function (posts) {
    var p = posts && posts[0]; if (!p) return;
    var d = new DOMParser().parseFromString((p.content && p.content.rendered) || '', 'text/html');
    var imgs = [].slice.call(d.querySelectorAll('img')).slice(0, 5);
    if (imgs.length < 3) return;
    $('mos').innerHTML = imgs.map(function (im, i) {
      return '<a href="' + esc(p.link) + '" aria-label="' + esc(im.getAttribute('alt') || 'Photo ' + (i + 1)) + '"><img src="' + esc(im.getAttribute('src')) + '" alt="' + esc(im.getAttribute('alt') || '') + '" loading="lazy"><span class="n">0' + (i + 1) + '</span></a>';
    }).join('');
    $('sht').innerHTML = '<a href="' + esc(p.link) + '">' + esc(strip(p.title && p.title.rendered)) + ' \u2192</a>';
    var cr = [].filter.call(d.querySelectorAll('p'), function (x) { return /^\s*Photos?:/i.test(x.textContent); })[0];
    $('shc').textContent = cr ? strip(cr.textContent).replace(/\s*Used with permission\.?/i, '') : '';
    $('shots').hidden = false;
  }).catch(function () {});

  // ---------- Video hub (newest GB videos, refreshed by the bot into videos.json) ----------
  var cur = 0;
  function show(i, play) {
    cur = i;
    var v = VIDEOS[i], pv = $('pv');
    $('ytl').href = 'https://www.youtube.com/watch?v=' + v.id;
    if (play) {
      pv.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + v.id + '?autoplay=1&rel=0&modestbranding=1" title="' + esc(v.title) + '" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>';
    } else {
      pv.style.backgroundImage = "url('" + thumb(v.id, true) + "'),url('" + thumb(v.id) + "')";
      pv.innerHTML = '<span class="play" aria-hidden="true"></span><div class="ov"><div class="meta">' + esc(v.tag) + '</div><h3>' + esc(v.title) + '</h3><div class="by">' + esc(v.channel) + ' \u00b7 YouTube</div></div>';
    }
    [].forEach.call(root.querySelectorAll('.it'), function (b, k) { b.classList.toggle('on', k === i); b.setAttribute('aria-pressed', k === i); });
  }
  function drawVideos() {
    $('pl').innerHTML = VIDEOS.map(function (v, i) {
      return '<button class="it" aria-pressed="false"><span class="th" style="background-image:url(\'' + thumb(v.id) + '\')"></span><span><small>' + esc(v.tag) + '</small><h4>' + esc(v.title) + '</h4></span></button>';
    }).join('');
    [].forEach.call(root.querySelectorAll('.it'), function (b, i) { b.addEventListener('click', function () { show(i, true); }); });
    show(0, false);
  }
  $('pv').addEventListener('click', function () { if (!this.querySelector('iframe')) show(cur, true); });
  $('pv').addEventListener('keydown', function (e) { if ((e.key === 'Enter' || e.key === ' ') && !this.querySelector('iframe')) { e.preventDefault(); show(cur, true); } });
  drawVideos();
  fetch(PAGES + '/videos.json' + bust()).then(function (r) { return r.json(); }).then(function (d) {
    var list = (d && d.videos || []).filter(function (v) { return v && /^[\w-]{11}$/.test(v.id); }).slice(0, 3);
    if (list.length === 3 && list.map(function (v) { return v.id; }).join() !== VIDEOS.map(function (v) { return v.id; }).join()) {
      if ($('pv').querySelector('iframe')) return; // don't interrupt someone already watching
      VIDEOS = list; drawVideos();
    }
  }).catch(function () {});
})();
