/* TYPEFLOW typing test engine */
(function () {
  const root = document.getElementById('typingTestApp');
  if (!root) return;

  const config = JSON.parse(root.dataset.config || '{}');
  const passageEl = document.getElementById('typingWords');
  const inputEl = document.getElementById('typingInput');
  const timeEl = document.getElementById('statTime');
  const wpmEl = document.getElementById('statWpm');
  const accEl = document.getElementById('statAccuracy');
  const correctEl = document.getElementById('statCorrect');
  const incorrectEl = document.getElementById('statIncorrect');
  const progressEl = document.getElementById('typingProgressBar');
  const hintEl = document.getElementById('testHintText');
  const restartBtn = document.getElementById('restartBtn');
  const newTestBtn = document.getElementById('newTestBtn');
  const fullscreenBtn = document.getElementById('fullscreenBtn');
  const resultLinkEl = document.getElementById('resultLink');

  const duration = parseInt(config.duration || 60, 10);
  const difficulty = config.difficulty || 'easy';
  const language = config.language || 'english';
  const mode = config.mode || 'timed';
  const isDaily = !!config.is_daily_challenge;
  const passageId = config.passage_id || null;
  const embeddedText = (config.custom_text || '').trim();
  const isEndless = mode === 'endless' || (new URLSearchParams(window.location.search).get('timed') === '0');

  let target = '';
  let typed = [];
  let started = false;
  let finished = false;
  let startTime = null;
  let timerId = null;
  let elapsed = 0;
  let samples = []; // {t, wpm, accuracy, errors}
  let lastSampleSecond = 0;
  let passageIds = [];
  let passagePart = 0;
  let loadingMore = false;
  let totalErrors = 0; // cumulative errors typed (including corrected)
  let pendingChars = []; // keystrokes typed while waiting for more text
  let suppressInputUntil = 0; // avoid double-processing keydown + input events

  function normalizeText(t) {
    return (t || '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  }

  function formatTime(seconds) {
    seconds = Math.max(0, Math.floor(seconds));
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return m + ':' + String(s).padStart(2, '0');
  }

  function calcMetrics() {
    const elapsedMinutes = elapsed > 0 ? (elapsed / 60) : 0;
    let correct = 0;
    let incorrect = 0;
    for (let i = 0; i < typed.length; i++) {
      if (typed[i] === target[i]) correct++;
      else incorrect++;
    }
    const total = typed.length;
    const accuracy = total > 0 ? (correct / total) * 100 : 100;
    const netWpm = elapsedMinutes > 0 ? (correct / 5) / elapsedMinutes : 0;
    const grossWpm = elapsedMinutes > 0 ? (total / 5) / elapsedMinutes : 0;
    const cpm = elapsedMinutes > 0 ? correct / elapsedMinutes : 0;
    return { correct, incorrect, total, accuracy, netWpm, grossWpm, cpm };
  }

  function updateStats() {
    const m = calcMetrics();
    const remaining = isEndless ? elapsed : Math.max(0, duration - elapsed);
    if (timeEl) timeEl.textContent = isEndless ? formatTime(elapsed) : formatTime(remaining);
    if (wpmEl) wpmEl.textContent = Math.round(m.netWpm).toString();
    if (accEl) accEl.textContent = (m.total === 0 ? 100 : m.accuracy).toFixed(0) + '%';
    if (correctEl) correctEl.textContent = String(m.correct);
    if (incorrectEl) incorrectEl.textContent = String(m.incorrect);

    const progress = isEndless
      ? 0
      : Math.min(100, duration > 0 ? (elapsed / duration) * 100 : 0);
    if (progressEl) progressEl.style.width = progress + '%';
  }

  function renderText() {
    if (!passageEl) return;
    // Render a sliding window around the caret so long passages and 30-minute
    // sessions stay fast instead of creating tens of thousands of DOM nodes.
    const from = Math.max(0, typed.length - 80);
    const to = Math.min(target.length, typed.length + 280);
    const frag = document.createDocumentFragment();
    for (let i = from; i < to; i++) {
      const span = document.createElement('span');
      span.className = 'char';
      const ch = target[i];
      span.textContent = ch;
      if (ch === ' ' || ch === '\n') span.classList.add('space');
      if (i < typed.length) {
        if (typed[i] === ch) span.classList.add('correct');
        else span.classList.add('incorrect');
      } else if (i === typed.length) {
        span.classList.add('current');
      }
      frag.appendChild(span);
    }
    passageEl.innerHTML = '';
    passageEl.appendChild(frag);
    // keep current char visible
    const current = passageEl.querySelector('.char.current');
    if (current) {
      const container = passageEl;
      const cTop = current.offsetTop;
      const cHeight = current.offsetHeight;
      const viewTop = container.scrollTop;
      const viewBottom = viewTop + container.clientHeight;
      if (cTop < viewTop + 20 || cTop + cHeight > viewBottom - 20) {
        container.scrollTop = Math.max(0, cTop - 60);
      }
    }
  }

  function setHint(msg) {
    if (hintEl) hintEl.textContent = msg;
  }

  async function loadPassage(append) {
    if (embeddedText) {
      const chunk = normalizeText(embeddedText);
      if (append) {
        if (chunk) target = target + '\n\n' + chunk;
      } else {
        target = chunk;
        passageIds = [];
      }
      return;
    }
    const part = append ? ++passagePart : 0;
    if (!append) passagePart = 0;
    const params = new URLSearchParams({
      duration: String(duration),
      difficulty: difficulty,
      language: language,
      mode: mode,
      part: String(part)
    });
    if (append && passageIds.length) params.set('exclude', passageIds.join(','));
    if (isDaily) params.set('challenge', '1');
    const res = await fetch('/api/test/passage?' + params.toString());
    if (!res.ok) throw new Error('Could not load passage');
    const data = await res.json();
    const newText = normalizeText(data.text || '');
    if (append) {
      if (newText) target = target + '\n\n' + newText;
    } else {
      target = newText;
    }
    if (!append) passageIds = [];
    if (Array.isArray(data.passages)) {
      data.passages.forEach(p => { if (p && p.id && !passageIds.includes(p.id)) passageIds.push(p.id); });
    }
  }

  function drainPendingChars() {
    let changed = false;
    while (pendingChars.length && typed.length < target.length) {
      appendChar(pendingChars.shift());
      changed = true;
    }
    if (changed) renderText();
    if (pendingChars.length) ensureMoreText();
  }

  async function ensureMoreText() {
    if (loadingMore || finished) return;
    const remaining = target.length - typed.length - pendingChars.length;
    if (remaining >= 500) return;
    loadingMore = true;
    try {
      await loadPassage(true);
      drainPendingChars();
      renderText();
    } catch (e) { /* ignore; timer will retry */ }
    loadingMore = false;
  }

  function startTimer() {
    if (timerId) clearInterval(timerId);
    timerId = setInterval(function () {
      if (!started || finished) return;
      elapsed = (Date.now() - startTime) / 1000;
      if (!isEndless && elapsed >= duration) {
        elapsed = duration;
        updateStats();
        finishTest();
        return;
      }
      // sample every second
      const sec = Math.floor(elapsed);
      if (sec > lastSampleSecond) {
        lastSampleSecond = sec;
        const m = calcMetrics();
        samples.push({
          t: sec,
          wpm: Number(m.netWpm.toFixed(2)),
          accuracy: Number(m.accuracy.toFixed(2)),
          errors: m.incorrect
        });
      }
      updateStats();
      if (target.length - typed.length < 600) ensureMoreText();
    }, 200);
  }

  function begin() {
    if (started || finished) return;
    started = true;
    startTime = Date.now();
    lastSampleSecond = 0;
    samples = [];
    setHint('Typing... stay focused and keep your accuracy high.');
    startTimer();
  }

  function finishTest() {
    if (finished) return;
    finished = true;
    if (timerId) { clearInterval(timerId); timerId = null; }
    if (started && startTime) {
      const actual = (Date.now() - startTime) / 1000;
      elapsed = isEndless ? actual : Math.min(duration, actual);
    }
    updateStats();
    renderText();
    setHint('Test complete. Submitting your results...');
    submitResults();
  }

  async function submitResults() {
    const m = calcMetrics();
    const payload = {
      target_text: target,
      typed_text: typed.join(''),
      duration_seconds: duration,
      elapsed_seconds: Number(elapsed.toFixed(2)),
      difficulty: difficulty,
      language: language,
      mode: mode,
      passage_id: passageId,
      is_daily_challenge: isDaily,
      wpm_series: samples.map(s => s.wpm),
      accuracy_series: samples.map(s => s.accuracy),
      errors_series: samples.map(s => s.errors),
      labels_series: samples.map(s => s.t)
    };
    try {
      const data = await window.typeflowFetchJSON('/api/test/submit', {
        method: 'POST',
        body: JSON.stringify(payload)
      });
      if (data.result_id) {
        window.location.href = '/results/' + data.result_id;
      } else {
        window.location.href = '/results/guest';
      }
    } catch (e) {
      console.error(e);
      setHint('Could not save results. You can still see your local stats above. Please try again.');
      // fallback: store locally for guest view
      try {
        sessionStorage.setItem('typeflow_last_result', JSON.stringify(payload));
      } catch (_) {}
    }
  }

  function appendChar(ch) {
    const expected = target[typed.length];
    if (ch !== expected) totalErrors++;
    typed.push(ch);
    if (window.TypeflowSound) window.TypeflowSound.playKey();
    updateStats();
  }

  function handleChar(ch) {
    if (finished) return;
    if (!started) begin();
    if (typed.length >= target.length) {
      // Queue keystrokes until fresh text arrives; never silently drop them.
      pendingChars.push(ch);
      ensureMoreText();
      return;
    }
    appendChar(ch);
    renderText();
    if (target.length - typed.length < 500) ensureMoreText();
  }

  function handleBackspace() {
    if (finished || typed.length === 0) return;
    typed.pop();
    updateStats();
    renderText();
  }

  function onKeyDown(e) {
    if (finished) return;
    // Ignore when typing in inputs outside the test
    const tag = (e.target && e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select' || e.target.isContentEditable) {
      if (e.target !== inputEl) return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) {
      // allow Ctrl+R browser refresh etc; but block copy/paste shortcuts
      return;
    }
    if (e.key === 'Tab') {
      e.preventDefault();
      // insert tab as spaces? ignore
      return;
    }
    if (e.key === 'Backspace') {
      e.preventDefault();
      handleBackspace();
      return;
    }
    if (e.key === 'Enter') {
      e.preventDefault();
      suppressInputUntil = performance.now() + 60;
      handleChar('\n');
      return;
    }
    if (e.key.length === 1) {
      e.preventDefault();
      suppressInputUntil = performance.now() + 60;
      handleChar(e.key);
      return;
    }
  }

  // Mobile/input handling (fallback for soft keyboards / IME)
  function onInput(e) {
    if (finished) return;
    const val = inputEl.value;
    if (!val) return;
    if (performance.now() < suppressInputUntil) {
      inputEl.value = '';
      return;
    }
    for (let i = 0; i < val.length; i++) {
      handleChar(val[i]);
    }
    inputEl.value = '';
  }

  function focusInput() {
    if (inputEl) inputEl.focus({ preventScroll: true });
  }

  async function restart() {
    if (timerId) { clearInterval(timerId); timerId = null; }
    started = false;
    finished = false;
    startTime = null;
    elapsed = 0;
    typed = [];
    samples = [];
    lastSampleSecond = 0;
    totalErrors = 0;
    passagePart = 0;
    pendingChars = [];
    setHint('Start typing to begin the test.');
    try {
      await loadPassage(false);
    } catch (e) {
      passageEl.innerHTML = '<div class="text-danger">Could not load a passage. Please refresh.</div>';
      return;
    }
    renderText();
    updateStats();
    focusInput();
  }

  // Buttons
  const finishBtn = document.getElementById('finishBtn');
  if (finishBtn) finishBtn.addEventListener('click', function(e){ e.preventDefault(); if (started && !finished) finishTest(); });
  if (restartBtn) restartBtn.addEventListener('click', function (e) { e.preventDefault(); restart(); });
  if (newTestBtn) newTestBtn.addEventListener('click', function () { window.location.href = '/test/setup'; });
  if (fullscreenBtn) fullscreenBtn.addEventListener('click', function () {
    const el = document.documentElement;
    if (!document.fullscreenElement) { (el.requestFullscreen || el.webkitRequestFullscreen || function(){}).call(el); }
    else { (document.exitFullscreen || document.webkitExitFullscreen || function(){}).call(document); }
  });

  // Focus handling
  if (passageEl) {
    passageEl.addEventListener('click', focusInput);
  }
  document.addEventListener('keydown', onKeyDown);
  if (inputEl) inputEl.addEventListener('input', onInput);

  // Prevent paste
  if (inputEl) inputEl.addEventListener('paste', function (e) { e.preventDefault(); });

  // Init
  (async function init() {
    setHint('Loading passage...');
    try {
      await loadPassage(false);
    } catch (e) {
      console.error(e);
      passageEl.innerHTML = '<div class="text-danger">Could not load a passage. Please check your connection and refresh.</div>';
      return;
    }
    if (!target) {
      passageEl.innerHTML = '<div class="text-muted">No passage available for this selection. Please try a different difficulty or language, or add passages in the admin panel.</div>';
      return;
    }
    renderText();
    updateStats();
    setHint('Start typing to begin the test.');
    // autofocus on desktop
    setTimeout(focusInput, 100);
  })();

})();
