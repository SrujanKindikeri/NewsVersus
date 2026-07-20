/* ============================================================
   Verse News – Main JavaScript
   ============================================================ */

(function () {
  'use strict';

  /* ── Auto-dismiss Django messages ────────────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('#django-messages .alert').forEach(function (alert) {
      setTimeout(function () {
        var bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
        if (bsAlert) bsAlert.close();
      }, 5000);
    });
  });

  /* ── Active nav link highlighting ────────────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var current = window.location.pathname;
    document.querySelectorAll('.navbar .nav-link').forEach(function (link) {
      if (link.getAttribute('href') === current) {
        link.classList.add('active');
        link.setAttribute('aria-current', 'page');
      }
    });
  });

  /* ── Reading progress bar (article detail) ───────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var bar  = document.getElementById('reading-progress');
    var body = document.getElementById('article-body');
    if (!bar || !body) return;

    function updateProgress() {
      var bodyRect   = body.getBoundingClientRect();
      var bodyTop    = bodyRect.top + window.scrollY;
      var bodyBottom = bodyTop + body.offsetHeight;
      var scrollPos  = window.scrollY + window.innerHeight;
      var pct = Math.min(100, Math.max(0,
        ((scrollPos - bodyTop) / (bodyBottom - bodyTop)) * 100
      ));
      bar.style.width = pct + '%';
      bar.setAttribute('aria-valuenow', Math.round(pct));
    }

    window.addEventListener('scroll', updateProgress, { passive: true });
    updateProgress();
  });

  /* ── Back to top button ──────────────────────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var btn = document.getElementById('back-to-top');
    if (!btn) return;

    window.addEventListener('scroll', function () {
      if (window.scrollY > 400) {
        btn.classList.add('visible');
      } else {
        btn.classList.remove('visible');
      }
    }, { passive: true });

    btn.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  });

  /* ── Breaking news ticker close ──────────────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var closeBtn = document.getElementById('ticker-close');
    var ticker   = document.getElementById('breaking-ticker');
    if (!closeBtn || !ticker) return;
    closeBtn.addEventListener('click', function () {
      ticker.style.display = 'none';
      try { sessionStorage.setItem('vn-ticker-closed', '1'); } catch (e) {}
    });
    try {
      if (sessionStorage.getItem('vn-ticker-closed') === '1') {
        ticker.style.display = 'none';
      }
    } catch (e) {}
  });

  /* ── Dark / light theme toggle ───────────────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var btn      = document.getElementById('theme-toggle');
    var htmlRoot = document.getElementById('html-root');
    if (!btn || !htmlRoot) return;

    function applyTheme(theme) {
      htmlRoot.setAttribute('data-bs-theme', theme);
      var icon = btn.querySelector('i');
      if (icon) {
        icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
      }
      try { localStorage.setItem('vn-theme', theme); } catch (e) {}
    }

    // Restore saved preference
    try {
      var saved = localStorage.getItem('vn-theme');
      if (saved === 'dark' || saved === 'light') applyTheme(saved);
    } catch (e) {}

    btn.addEventListener('click', function () {
      var current = htmlRoot.getAttribute('data-bs-theme') || 'light';
      applyTheme(current === 'dark' ? 'light' : 'dark');
    });
  });

  /* ── Dashboard: unsaved-changes warning ──────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var form = document.getElementById('article-form');
    if (!form) return;

    var isDirty      = false;
    var isSubmitting = false;

    form.addEventListener('input',  function () { isDirty = true; });
    form.addEventListener('change', function () { isDirty = true; });
    form.addEventListener('submit', function () { isSubmitting = true; });

    window.addEventListener('beforeunload', function (e) {
      if (isDirty && !isSubmitting) {
        e.preventDefault();
        e.returnValue = 'You have unsaved changes. Leave anyway?';
      }
    });

    /* Autosave indicator next to status pill */
    var indicator = document.getElementById('autosave-indicator');
    if (indicator) {
      var timer;
      form.addEventListener('input', function () {
        clearTimeout(timer);
        indicator.textContent = 'Unsaved changes…';
        indicator.className   = 'small text-warning ms-1';
        timer = setTimeout(function () {
          indicator.textContent = '';
        }, 3000);
      });
    }
  });

  /* ── Review page: confirm publish ────────────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('input[name="decision"][value="publish"]').forEach(function (input) {
      input.closest('form').addEventListener('submit', function (e) {
        if (!confirm('Publish this article? It will go live immediately.')) {
          e.preventDefault();
        }
      });
    });
  });

  /* ── Dashboard sidebar: highlight current path ───────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var path  = window.location.pathname;
    var query = window.location.search;

    document.querySelectorAll('.vn-dash-link').forEach(function (link) {
      var href = link.getAttribute('href');
      if (!href || href === '#') return;

      // Exact match or match including query string (for status filter tabs)
      if (path + query === href || path === href) {
        link.classList.add('active');
      }
    });
  });

  /* ── Notification badge: live count via fetch ─────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var badge = document.getElementById('notif-badge-count');
    if (!badge) return;

    function refreshCount() {
      fetch('/news/newsroom/notifications/', {
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'Accept': 'application/json',
        }
      })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (!data || data.count === undefined) return;
        if (data.count > 0) {
          badge.textContent   = data.count;
          badge.style.display = 'inline-flex';
        } else {
          badge.textContent   = '';
          badge.style.display = 'none';
        }
      })
      .catch(function () {});
    }

    refreshCount();
    setInterval(refreshCount, 60000);
  });

  /* ── Review queue: quick-reject inline toggle ─────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-toggle-reject]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var target = document.getElementById(btn.dataset.toggleReject);
        if (target) {
          target.classList.toggle('d-none');
          target.querySelector('textarea') && target.querySelector('textarea').focus();
        }
      });
    });
  });

  /* ── Workflow status transition confirm ───────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-confirm]').forEach(function (el) {
      el.addEventListener('click', function (e) {
        if (!confirm(el.dataset.confirm)) {
          e.preventDefault();
        }
      });
    });
  });

  /* ── Role update: inline select submit ───────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('.vn-role-select').forEach(function (select) {
      select.addEventListener('change', function () {
        var form = select.closest('form');
        if (form) form.submit();
      });
    });
  });

  /* ── Article form: char counter for excerpt ──────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var excerpt = document.querySelector('[name="excerpt"]');
    var counter = document.getElementById('excerpt-counter');
    if (!excerpt || !counter) return;

    function update() {
      var len  = excerpt.value.length;
      var max  = 500;
      var left = max - len;
      counter.textContent = left + ' characters remaining';
      counter.className = left < 50
        ? 'text-danger small mt-1'
        : left < 100
          ? 'text-warning small mt-1'
          : 'text-muted small mt-1';
    }
    excerpt.addEventListener('input', update);
    update();
  });

}());

  /* ── Button loading states on form submit ────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    // All forms that have submit buttons – show spinner on submit
    document.querySelectorAll('form[method="post"]').forEach(function (form) {
      // Skip the article editor form (it has its own dirty-check)
      if (form.id === 'article-form') return;

      form.addEventListener('submit', function () {
        var btn = form.querySelector('[type="submit"]:not([data-no-loading])');
        if (btn) {
          btn.classList.add('btn-loading');
          // Restore after 8s max in case of server error
          setTimeout(function () { btn.classList.remove('btn-loading'); }, 8000);
        }
      });
    });
  });

  /* ── Footer newsletter AJAX enhancement ──────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    var form = document.getElementById('footer-newsletter-form');
    if (!form) return;

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var email  = form.querySelector('[name="email"]').value;
      var csrf   = form.querySelector('[name="csrfmiddlewaretoken"]').value;
      var btn    = form.querySelector('[type="submit"]');

      btn.classList.add('btn-loading');
      btn.disabled = true;

      fetch(form.action, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
          'X-Requested-With': 'XMLHttpRequest',
        },
        body: 'email=' + encodeURIComponent(email) + '&csrfmiddlewaretoken=' + encodeURIComponent(csrf),
      })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        btn.classList.remove('btn-loading');
        btn.disabled = false;
        if (data.success) {
          form.innerHTML = '<p class="text-success fw-semibold mb-0">' +
            '<i class="bi bi-check-circle me-2"></i>' + data.message + '</p>';
        } else {
          var input = form.querySelector('[name="email"]');
          if (input) input.classList.add('is-invalid');
        }
      })
      .catch(function () {
        btn.classList.remove('btn-loading');
        btn.disabled = false;
      });
    });
  });

}());
