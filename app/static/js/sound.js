/* TYPEFLOW keyboard click sound (offline, no external assets) */
(function () {
  const STORAGE_KEY = 'typeflow_keyboard_sound';
  const SOUND_URL = '/static/sounds/keyclick.wav';
  const body = document.body;
  const serverEnabled = body.dataset.soundEnabled !== 'false';
  const isAuthenticated = body.dataset.authenticated === 'true';

  // Registered users: DB setting is authoritative (and synced to localStorage).
  // Guests: remember their choice in this browser; default is sound on.
  let enabled = isAuthenticated
    ? serverEnabled
    : (localStorage.getItem(STORAGE_KEY) !== 'false');
  if (isAuthenticated) {
    localStorage.setItem(STORAGE_KEY, enabled ? 'true' : 'false');
  }

  let ctx = null;
  let buffer = null;
  let loading = null;

  function loadBuffer() {
    if (buffer) return Promise.resolve(buffer);
    if (loading) return loading;
    loading = fetch(SOUND_URL)
      .then(function (res) { return res.ok ? res.arrayBuffer() : Promise.reject(new Error('sound missing')); })
      .then(function (data) {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return null;
        if (!ctx) ctx = new AudioCtx();
        return ctx.decodeAudioData(data);
      })
      .then(function (decoded) { buffer = decoded; return decoded; })
      .catch(function () { return null; });
    return loading;
  }

  function playKey() {
    if (!enabled) return;
    loadBuffer().then(function (audio) {
      if (!audio || !enabled) return;
      if (ctx.state === 'suspended') ctx.resume().catch(function () {});
      const src = ctx.createBufferSource();
      src.buffer = audio;
      // tiny pitch variation so fast typing sounds natural instead of robotic
      src.playbackRate.value = 0.94 + Math.random() * 0.14;
      const gain = ctx.createGain();
      gain.gain.value = 1.0;
      src.connect(gain);
      gain.connect(ctx.destination);
      src.start();
    }).catch(function () { /* audio is optional */ });
  }

  function setEnabled(value, persist) {
    enabled = !!value;
    if (persist !== false) {
      localStorage.setItem(STORAGE_KEY, enabled ? 'true' : 'false');
    }
    document.dispatchEvent(new CustomEvent('typeflow:soundchange', { detail: { enabled: enabled } }));
  }

  window.TypeflowSound = {
    isEnabled: function () { return enabled; },
    setEnabled: setEnabled,
    playKey: playKey
  };

  // Guest toggle on the Settings page (no account required)
  const guestToggle = document.getElementById('guestKeyboardSounds');
  if (guestToggle) {
    guestToggle.checked = enabled;
    guestToggle.addEventListener('change', function () {
      setEnabled(guestToggle.checked);
      const note = document.getElementById('guestSoundNote');
      if (note) note.textContent = guestToggle.checked ? 'Typing sound is on.' : 'Typing sound is off.';
      if (guestToggle.checked) playKey();
    });
  }

  // Preview click when enabling keyboard sound in registered Settings
  document.addEventListener('change', function (e) {
    if (e.target && e.target.id === 'keyboardSounds' && e.target.checked) playKey();
  });
})();
