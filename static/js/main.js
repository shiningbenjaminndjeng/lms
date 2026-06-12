/* EduPlatform LMS — main.js */

// ─── PANELS ────────────────────────────────────────
function togglePanel(id) {
  const el = document.getElementById(id);
  if (!el) return;
  const isHidden = el.style.display === 'none' || el.style.display === '';
  el.style.display = isHidden ? 'block' : 'none';
  if (isHidden) el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ─── PROGRESS SLIDER ───────────────────────────────
async function updateProgress(slider) {
  const eid = slider.dataset.eid;
  const val = slider.value;

  // update label next to slider
  const label = slider.closest('.enroll-detail-right').querySelector('.progress-pct');
  if (label) label.textContent = val + '%';

  // update progress bar in same row
  const bar = slider.closest('.enroll-detail-item')?.querySelector('.progress-fill');
  if (bar) bar.style.width = val + '%';

  // debounce API call
  clearTimeout(slider._timer);
  slider._timer = setTimeout(async () => {
    try {
      const fd = new FormData();
      fd.append('progress', val);
      fd.append('completed', val === '100' ? 'true' : 'false');
      const res = await fetch(`/enrollments/${eid}/progress`, { method: 'POST', body: fd });
      const data = await res.json();
      if (data.success && val === '100') {
        showToast('Formation marquée comme terminée ✓', 'success');
        setTimeout(() => location.reload(), 1200);
      }
    } catch (e) { console.error(e); }
  }, 600);
}

// ─── TOAST NOTIFICATIONS ───────────────────────────
function showToast(msg, type = 'success') {
  const toast = document.createElement('div');
  toast.className = `flash flash-${type}`;
  toast.style.cssText = `
    position: fixed; bottom: 1.5rem; right: 1.5rem;
    z-index: 9999; min-width: 280px;
    animation: slideIn .3s ease;
    box-shadow: 0 8px 24px rgba(0,0,0,.5);
  `;
  toast.innerHTML = `
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
      ${type === 'success'
        ? '<polyline points="20 6 9 17 4 12"/>'
        : '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>'}
    </svg>
    ${msg}
    <button class="flash-close" onclick="this.parentElement.remove()">×</button>
  `;
  document.body.appendChild(toast);
  setTimeout(() => toast.style.opacity = '0', 3000);
  setTimeout(() => toast.remove(), 3300);
}

// ─── AUTO-DISMISS FLASH MESSAGES ───────────────────
document.querySelectorAll('.flash').forEach(el => {
  setTimeout(() => {
    el.style.transition = 'opacity .4s ease';
    el.style.opacity = '0';
    setTimeout(() => el.remove(), 400);
  }, 4000);
});

// ─── PROGRESS BAR ANIMATION ────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Animate progress bars on load
  document.querySelectorAll('.progress-fill').forEach(bar => {
    const target = bar.style.width;
    bar.style.width = '0%';
    requestAnimationFrame(() => {
      setTimeout(() => { bar.style.width = target; }, 100);
    });
  });

  // Animate stat numbers
  document.querySelectorAll('.stat-value').forEach(el => {
    const target = parseInt(el.textContent);
    if (isNaN(target)) return;
    let current = 0;
    const step = Math.ceil(target / 30);
    const timer = setInterval(() => {
      current = Math.min(current + step, target);
      el.textContent = current;
      if (current >= target) clearInterval(timer);
    }, 30);
  });

  // Confirm delete forms (extra safety)
  document.querySelectorAll('form[data-confirm]').forEach(form => {
    form.addEventListener('submit', e => {
      if (!confirm(form.dataset.confirm)) e.preventDefault();
    });
  });

  // Close sidebar on outside click (mobile)
  document.addEventListener('click', e => {
    const sidebar = document.getElementById('sidebar');
    const toggle = document.querySelector('.sidebar-toggle');
    if (sidebar && sidebar.classList.contains('open') &&
        !sidebar.contains(e.target) && !toggle.contains(e.target)) {
      sidebar.classList.remove('open');
    }
  });

  // Quiz answer highlight on select
  document.querySelectorAll('.quiz-answer-label').forEach(label => {
    const radio = label.querySelector('input[type=radio]');
    if (!radio) return;
    radio.addEventListener('change', () => {
      const group = document.querySelectorAll(`input[name="${radio.name}"]`);
      group.forEach(r => {
        r.closest('.quiz-answer-label').style.background = '';
        r.closest('.quiz-answer-label').style.borderColor = '';
      });
      label.style.borderColor = 'var(--purple)';
      label.style.background = 'var(--purple-glow)';
    });
  });

  // Keyboard shortcut: Escape closes panels
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') {
      document.querySelectorAll('.slide-panel').forEach(p => {
        if (p.style.display !== 'none') p.style.display = 'none';
      });
    }
  });
});
