/**
 * dashboard.js — BreachIntel UI interactions
 * Handles: scan trigger, toast notifications, live clock, auto-refresh
 */

'use strict';

/* ── Toast utility ───────────────────────────────────────────────────── */
function showToast(message, type = 'info') {
  const toast = document.getElementById('toast');
  if (!toast) return;
  toast.textContent = message;
  toast.className = 'toast show' + (type === 'error' ? ' error' : '');
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => {
    toast.className = 'toast';
  }, 3500);
}

/* ── Trigger manual pipeline run ─────────────────────────────────────── */
async function triggerRun() {
  const btn = document.querySelector('.run-btn');
  const originalText = btn ? btn.textContent : '';
  if (btn) {
    btn.textContent = '⟳ SCANNING...';
    btn.disabled = true;
  }
  showToast('⟳ Pipeline run triggered...');

  try {
    const resp = await fetch('/api/v1/trigger-run', { method: 'POST' });
    const data = await resp.json();

    if (resp.status === 202) {
      showToast('✓ Scan started — page will refresh in 15s');
      setTimeout(() => window.location.reload(), 15000);
    } else if (resp.status === 401) {
      showToast('✗ Unauthorized — set API_SECRET in .env', 'error');
    } else {
      showToast(`✗ Error: ${data.error || 'Unknown'}`, 'error');
    }
  } catch (err) {
    showToast('✗ Request failed — server may be busy', 'error');
  } finally {
    if (btn) {
      btn.textContent = originalText;
      btn.disabled = false;
    }
  }
}

/* ── Live clock in topbar (subtle) ───────────────────────────────────── */
function initClock() {
  const el = document.createElement('span');
  el.className = 'count-badge';
  el.style.marginLeft = '0.5rem';
  const breadcrumb = document.querySelector('.breadcrumb');
  if (breadcrumb) breadcrumb.appendChild(el);

  function tick() {
    const now = new Date();
    el.textContent = now.toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
  }
  tick();
  setInterval(tick, 1000);
}

/* ── Animate stat values on load ─────────────────────────────────────── */
function animateCounters() {
  document.querySelectorAll('.stat-value').forEach(el => {
    const target = parseInt(el.textContent, 10);
    if (isNaN(target) || target === 0) return;
    let current = 0;
    const step = Math.max(1, Math.ceil(target / 30));
    const interval = setInterval(() => {
      current = Math.min(current + step, target);
      el.textContent = current;
      if (current >= target) clearInterval(interval);
    }, 30);
  });
}

/* ── Keyboard shortcut: / to focus search ───────────────────────────── */
function initShortcuts() {
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement.tagName !== 'INPUT') {
      e.preventDefault();
      const searchInput = document.querySelector('.search-input');
      if (searchInput) searchInput.focus();
    }
    if (e.key === 'Escape') {
      const searchInput = document.querySelector('.search-input');
      if (searchInput && document.activeElement === searchInput) searchInput.blur();
    }
  });
}

/* ── Row hover: show full title in status bar ────────────────────────── */
function initRowTooltips() {
  document.querySelectorAll('.article-row').forEach(row => {
    row.addEventListener('mouseenter', () => {
      const title = row.querySelector('.article-title');
      if (title) document.title = `${title.textContent.trim().slice(0, 60)} — BreachIntel`;
    });
    row.addEventListener('mouseleave', () => {
      document.title = 'BreachIntel — Threat Intelligence Dashboard';
    });
  });
}

/* ── Risk bar animation on scroll into view ──────────────────────────── */
function initRiskBarAnimation() {
  if (!('IntersectionObserver' in window)) return;

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.transition = 'height 0.6s ease';
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.risk-fill').forEach(el => observer.observe(el));
}

/* ── API health ping (shows degraded banner if DB is down) ───────────── */
async function checkHealth() {
  try {
    const resp = await fetch('/api/v1/health');
    if (!resp.ok) {
      const banner = document.createElement('div');
      banner.style.cssText =
        'position:fixed;top:0;left:0;right:0;z-index:9998;background:#ff1744;' +
        'color:#000;font-family:monospace;font-size:0.7rem;text-align:center;' +
        'padding:0.3rem;letter-spacing:0.08em;';
      banner.textContent = '⚠ DATABASE OFFLINE — Some features may be unavailable';
      document.body.prepend(banner);
    }
  } catch (_) {
    // Silently fail — network error during check
  }
}

/* ── Bootstrap ───────────────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', () => {
  initClock();
  animateCounters();
  initShortcuts();
  initRowTooltips();
  initRiskBarAnimation();
  checkHealth();

  // Highlight active nav link based on current URL params
  const url = new URL(window.location.href);
  const label = url.searchParams.get('label');
  const risk = url.searchParams.get('risk');
  if (label || risk) {
    document.querySelectorAll('.nav-link').forEach(link => {
      const linkUrl = new URL(link.href, window.location.origin);
      const linkLabel = linkUrl.searchParams.get('label');
      const linkRisk = linkUrl.searchParams.get('risk');
      if (linkLabel === label && linkRisk === risk) {
        link.classList.add('active');
      }
    });
  }
});
