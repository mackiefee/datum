import { html, useEffect, useMemo, useState } from '../lib/react.js';
import { Ic, DatumMark } from './Icon.js';
import { REVIT_LINK_KINDS as KINDS, parseRevitLinkUrl } from '../utils/revitLink.js';

export { parseRevitLinkUrl };

let lastTriggeredUri = '';
let lastTriggeredAt = 0;

/**
 * Trigger the local Universal Toolkit utk:// protocol on page load via hidden <iframe>
 * (works without requiring user activation; guarded against StrictMode double-mount).
 */
export function triggerUtkProtocol(utkUri, force = false) {
  if (typeof document === 'undefined' || !utkUri || !/^utk:\/\/open\?/i.test(utkUri)) return false;
  const now = Date.now();
  if (!force && utkUri === lastTriggeredUri && now - lastTriggeredAt < 1500) {
    return false;
  }
  lastTriggeredUri = utkUri;
  lastTriggeredAt = now;
  try {
    const ifr = document.createElement('iframe');
    ifr.style.display = 'none';
    ifr.setAttribute('aria-hidden', 'true');
    ifr.src = utkUri;
    document.body.appendChild(ifr);
    window.setTimeout(() => {
      try {
        ifr.remove();
      } catch (e) {}
    }, 2500);
    return true;
  } catch (e) {
    return false;
  }
}

function copyText(text) {
  if (typeof navigator !== 'undefined' && navigator.clipboard && navigator.clipboard.writeText) {
    return navigator.clipboard.writeText(text).then(() => true).catch(() => false);
  }
  return Promise.resolve(false);
}

export function RevitLinkModal({ linkCtx, res = [], onClose, onOpenDoc, onOpenType, flash }) {
  const [pulseCount, setPulseCount] = useState(0);

  useEffect(() => {
    if (!linkCtx || !linkCtx.utkUri) return;
    setPulseCount(0);
    triggerUtkProtocol(linkCtx.utkUri);
  }, [linkCtx?.utkUri]);

  useEffect(() => {
    if (!linkCtx) return;
    const onKey = (e) => {
      if (e.key === 'Escape') onClose?.();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [linkCtx, onClose]);

  const related = useMemo(() => {
    if (!linkCtx || !Array.isArray(res) || !res.length) return [];
    const raw = [
      linkCtx.n,
      linkCtx.c,
      linkCtx.f,
      linkCtx.tp,
      linkCtx.k === 'sheet' ? 'sheet legend schedule' : '',
      linkCtx.k === 'view' ? 'view template rcp plan' : '',
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase();
    const tokens = raw.split(/[^a-z0-9]+/).filter((w) => w.length >= 2);
    if (!tokens.length) return [];
    return res
      .map((item) => {
        const hay = `${item.title || ''} ${item.desc || item.sum || ''} ${(item.tags || []).join(' ')} ${(item.body || '').slice(0, 500)}`.toLowerCase();
        let score = 0;
        for (const tok of tokens) {
          if (hay.includes(tok)) score += tok.length >= 4 ? 3 : 1;
        }
        return { item, score };
      })
      .filter((x) => x.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, 4)
      .map((x) => x.item);
  }, [linkCtx, res]);

  if (!linkCtx) return null;

  const meta = KINDS[linkCtx.k] || KINDS.elem;
  const typeSummary = [linkCtx.c, linkCtx.f, linkCtx.tp].filter(Boolean).join(' · ');

  const handleCopyDatumLink = async () => {
    const ok = await copyText(linkCtx.webUrl);
    if (flash) flash(ok ? 'Copied Datum Revit link' : 'Clipboard unavailable');
  };

  const handleCopyUtk = async () => {
    const ok = await copyText(linkCtx.utkUri);
    if (flash) flash(ok ? 'Copied utk:// protocol URI' : 'Clipboard unavailable');
  };

  return html`<div className="ov rvt-lk-ov" role="dialog" aria-modal="true" aria-label="Open in Autodesk Revit" onClick=${onClose}>
    <div className="rvt-lk-card" onClick=${(e) => e.stopPropagation()}>
      <button type="button" className="x" onClick=${onClose} aria-label="Close"><${Ic} n="x" s=${15} /></button>

      <div className="rvt-lk-top">
        <${DatumMark} s=${30} />
        <div className="rvt-lk-badges">
          <span className="pill" style=${{ '--c': meta.color }}><${Ic} n=${meta.icon} s=${12} /> ${meta.label}</span>
          <span className="rvt-lk-live">
            <i></i>
            ${pulseCount > 0 ? 'Re-sent to Autodesk Revit' : 'Sent to Autodesk Revit'}
          </span>
        </div>
      </div>

      <h2 className="rvt-lk-title">${linkCtx.n || `${meta.short} ${linkCtx.u.slice(0, 8)}`}</h2>

      <div className="insp-group" style=${{ marginTop: 14 }}>
        <div className="insp-row">
          <span className="insp-k">Revit Model<small>Target project file</small></span>
          <span className="insp-v"><span className="insp-val-txt">${linkCtx.t || 'Active Revit Model'}</span></span>
        </div>
        ${typeSummary &&
        html`<div className="insp-row">
          <span className="insp-k">Type Context<small>Category · Family · Type</small></span>
          <span className="insp-v"><span className="insp-val-txt">${typeSummary}</span></span>
        </div>`}
        <div className="insp-row">
          <span className="insp-k">UniqueId<small>Persistent Revit GUID</small></span>
          <span className="insp-v"><code className="rvt-lk-uid">${linkCtx.u}</code></span>
        </div>
      </div>

      <div className="rvt-lk-acts">
        <a
          className="btn p"
          href=${linkCtx.utkUri}
          onClick=${() => {
            setPulseCount((c) => c + 1);
            if (flash) flash('Sent deep link to Autodesk Revit (utk://)');
          }}
        >
          <${Ic} n="openx" s=${15} /> Open in Revit
        </a>
        ${(typeSummary || linkCtx.k === 'elem') &&
        onOpenType &&
        html`<button
          type="button"
          className="btn"
          onClick=${() => {
            onOpenType({
              category: linkCtx.c || '',
              family: linkCtx.f || '',
              typeName: linkCtx.tp || linkCtx.n || '',
            });
            onClose();
          }}
        >
          <${Ic} n="layers" s=${15} /> Inspect Type in Datum
        </button>`}
        <button type="button" className="btn" onClick=${handleCopyDatumLink}>
          <${Ic} n="link" s=${15} /> Copy Datum Link
        </button>
        <button type="button" className="btn" onClick=${handleCopyUtk} title="Copy raw utk:// protocol URI">
          Copy utk://
        </button>
      </div>

      ${related.length > 0 &&
      onOpenDoc &&
      html`<div className="rvt-lk-rel">
        <div className="insp-sec-hdr" style=${{ paddingLeft: 2 }}>Related Datum Standards</div>
        <div className="insp-group">
          ${related.map(
            (doc) => html`<button
              key=${doc.id}
              type="button"
              className="insp-act"
              onClick=${() => {
                onOpenDoc(doc.id);
                onClose();
              }}
            >
              <span className="insp-act-ico"><${Ic} n="doc" s=${15} /></span>
              <span className="insp-act-lbl">${doc.title}</span>
              <span className="insp-act-end"><${Ic} n="chev" s=${14} /></span>
            </button>`
          )}
        </div>
      </div>`}

      <p className="rvt-lk-foot">
        Hosted by Datum · Works with Universal Toolkit’s <code>utk://</code> handler in Autodesk Revit.
      </p>
    </div>
  </div>`;
}
