/**
 * Accessible modal dialog and toast notification helpers.
 */
import { esc } from '../utils/format.js';

export function showToast(message, type = 'info') {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.innerHTML = `<span>${esc(message)}</span>`;
  root.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity 200ms ease';
    setTimeout(() => el.remove(), 220);
  }, 3800);
}

export function closeModal() {
  const root = document.getElementById('modal-root');
  if (root) root.innerHTML = '';
}

export function openModal({ title, subtitle = '', bodyHtml, footerHtml = '', maxWidth = '680px', onMount = null }) {
  const root = document.getElementById('modal-root');
  if (!root) return;

  root.innerHTML = `
    <div class="modal-backdrop" id="crc-modal-backdrop">
      <div class="modal-panel" style="max-width:${maxWidth};" role="dialog" aria-modal="true">
        <div class="modal-header">
          <div>
            <h3 style="font-size:16px;">${esc(title)}</h3>
            ${subtitle ? `<p style="font-size:12.5px;color:var(--ink-muted);margin-top:2px;">${esc(subtitle)}</p>` : ''}
          </div>
          <button class="btn btn-ghost btn-sm" id="crc-modal-close" aria-label="Close modal">✕</button>
        </div>
        <div class="modal-body">${bodyHtml}</div>
        ${footerHtml ? `<div class="modal-footer">${footerHtml}</div>` : ''}
      </div>
    </div>
  `;

  const closeBtn = document.getElementById('crc-modal-close');
  const backdrop = document.getElementById('crc-modal-backdrop');
  if (closeBtn) closeBtn.onclick = closeModal;
  if (backdrop) {
    backdrop.onclick = (e) => {
      if (e.target === backdrop) closeModal();
    };
  }
  const onKey = (e) => {
    if (e.key === 'Escape') {
      closeModal();
      window.removeEventListener('keydown', onKey);
    }
  };
  window.addEventListener('keydown', onKey);

  if (typeof onMount === 'function') {
    onMount(root);
  }
}
