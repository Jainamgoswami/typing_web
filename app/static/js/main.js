/* TYPEFLOW main.js */
(function () {
  const root = document.documentElement;
  const btn = document.getElementById('themeToggleBtn');
  const icon = document.getElementById('themeToggleIcon');

  function applyTheme(theme) {
    root.setAttribute('data-theme', theme);
    document.body.classList.toggle('theme-dark', theme === 'dark');
    document.body.classList.toggle('theme-light', theme !== 'dark');
    if (icon) {
      icon.className = theme === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
    }
    localStorage.setItem('typeflow_theme', theme);
  }

  const saved = localStorage.getItem('typeflow_theme');
  if (saved === 'dark' || saved === 'light') {
    applyTheme(saved);
  } else {
    // keep server-provided theme
    const server = root.getAttribute('data-theme') || 'light';
    applyTheme(server);
  }

  if (btn) {
    btn.addEventListener('click', function () {
      const current = root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
      applyTheme(current === 'dark' ? 'light' : 'dark');
    });
  }

  // CSRF helper
  window.typeflowCSRF = function () {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
  };

  window.typeflowFetchJSON = async function (url, options) {
    options = options || {};
    const headers = Object.assign({
      'Content-Type': 'application/json',
      'X-CSRFToken': window.typeflowCSRF()
    }, options.headers || {});
    const res = await fetch(url, Object.assign({}, options, { headers }));
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.error || 'Request failed');
      err.data = data;
      err.status = res.status;
      throw err;
    }
    return data;
  };

  // Register service worker (basic offline support)
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('/service-worker.js').catch(function () { /* ignore */ });
    });
  }
})();
