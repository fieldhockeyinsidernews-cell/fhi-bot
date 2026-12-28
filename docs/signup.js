/* FHI email sign-up: sends <form class="fhi-su"> forms to Kit without leaving the page.
   If the in-page request fails for any reason, the form submits normally to Kit instead,
   so nobody's sign-up is ever lost. Kit then emails them a confirm link (double opt-in). */
(function () {
  function msg(form, text, ok) {
    var m = form.querySelector('.fhi-su-msg');
    if (!m) { m = document.createElement('p'); m.className = 'fhi-su-msg'; form.appendChild(m); }
    m.textContent = text;
    m.setAttribute('role', 'status');
    m.style.fontWeight = '700';
    m.style.margin = '10px 0 0';
    m.style.color = ok ? 'inherit' : '#c0392b';
  }
  function handle(form) {
    if (form.getAttribute('data-fhi-bound')) return;
    form.setAttribute('data-fhi-bound', '1');
    form.addEventListener('submit', function (ev) {
      var email = form.querySelector('input[type=email]');
      if (!email || !email.value) return;
      ev.preventDefault();
      var btn = form.querySelector('button');
      if (btn) { btn.disabled = true; btn.textContent = 'Signing you up\u2026'; }
      fetch(form.action, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } })
        .then(function (r) { if (!r.ok) throw new Error('status ' + r.status); return r.json().catch(function () { return {}; }); })
        .then(function () {
          form.querySelectorAll('input,button').forEach(function (el) { el.style.display = 'none'; });
          msg(form, 'Nearly there! Check your inbox and tap the button in our email to confirm.', true);
        })
        .catch(function () {
          form.setAttribute('data-fhi-bound', 'fallback');
          form.submit();
        });
    });
  }
  window.fhiSignup = handle;
  function scan() { document.querySelectorAll('form.fhi-su').forEach(handle); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', scan); else scan();
})();
