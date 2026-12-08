import { createPortal } from 'react-dom';
import { html, Fragment, useState, useEffect, useRef } from '../../lib/react.js';
import { Ic } from '../../components/Icon.js';
import { safeUrl } from '../../utils/sanitizeCore.js';
import { linkDisplayHost } from '../../utils/planner.js';

export function formatSnippetPreview(txt = '', maxChars = 1200) {
  const s = String(txt || '');
  if (!s || s.length <= maxChars) return s;
  return `${s.slice(0, maxChars)}\n… (+${(s.length - maxChars).toLocaleString()} chars — click Copy for full code)`;
}

export function ScriptLinkRow({
  entry,
  isHighlighted = false,
  isExpanded = false,
  isCopied = false,
  onToggleExpand,
  onCopy,
  onTogglePin,
  onOpenStandard,
  onInspect,
  onEdit,
  onShare,
  onSuggestToTeam,
  onDelete,
}) {
  const icoName =
    entry.kind === 'script' || entry.kind === 'snippet'
      ? 'code'
      : entry.kind === 'tool'
      ? 'service'
      : entry.kind === 'template'
      ? 'template'
      : entry.kind === 'media'
      ? 'media'
      : 'link';
  const icoColor =
    entry.kind === 'script' || entry.kind === 'snippet'
      ? '#bf5af2'
      : entry.kind === 'tool'
      ? 'var(--amber)'
      : entry.kind === 'template'
      ? 'var(--green)'
      : entry.kind === 'media'
      ? '#ff375f'
      : '#0a84ff';
  const kindLabel =
    entry.kind === 'script' || entry.kind === 'snippet'
      ? 'Script'
      : entry.kind === 'tool'
      ? 'Tool'
      : entry.kind === 'template'
      ? 'Template'
      : entry.kind === 'media'
      ? 'Media'
      : 'Link';

  const firstCodeLine = entry.snippet
    ? (String(entry.snippet)
        .split(/\r?\n/)
        .map((l) => l.trim())
        .find(Boolean) || '').slice(0, 72)
    : '';
  const copyTxt = entry.snippet || entry.url || entry.notes || '';
  const hasNotes = Boolean(entry.notes && entry.notes !== entry.snippet);

  const [menuPos, setMenuPos] = useState(null);
  const moreBtnRef = useRef(null);
  const moreMenuRef = useRef(null);
  const portalRoot = typeof document !== 'undefined' ? document.body : null;

  const hasSecondaryMenu = Boolean(
    (entry.snippet && onToggleExpand) ||
      (copyTxt && onCopy) ||
      (entry.snippet && entry.url) ||
      (onOpenStandard && entry.source === 'team') ||
      onTogglePin ||
      onInspect ||
      onEdit ||
      onShare ||
      onSuggestToTeam ||
      onDelete
  );

  const openMenu = () => {
    if (menuPos) {
      setMenuPos(null);
      return;
    }
    const el = moreBtnRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const menuW = 204;
    const left = Math.max(8, Math.min(rect.right - menuW, window.innerWidth - menuW - 8));
    const openUp = window.innerHeight - rect.bottom < 250 && rect.top > 250;
    setMenuPos(
      openUp
        ? { left, top: null, bottom: Math.max(8, window.innerHeight - rect.top + 6) }
        : { left, top: Math.max(8, rect.bottom + 6), bottom: null }
    );
  };

  useEffect(() => {
    if (!menuPos) return undefined;
    const onDown = (e) => {
      if (moreBtnRef.current && moreBtnRef.current.contains(e.target)) return;
      if (moreMenuRef.current && moreMenuRef.current.contains(e.target)) return;
      setMenuPos(null);
    };
    const onKey = (e) => {
      if (e.key === 'Escape') {
        e.stopPropagation();
        setMenuPos(null);
      }
    };
    const onScroll = (e) => {
      if (moreMenuRef.current && e.target && moreMenuRef.current.contains(e.target)) return;
      setMenuPos(null);
    };
    document.addEventListener('mousedown', onDown, true);
    document.addEventListener('keydown', onKey, true);
    window.addEventListener('scroll', onScroll, true);
    return () => {
      document.removeEventListener('mousedown', onDown, true);
      document.removeEventListener('keydown', onKey, true);
      window.removeEventListener('scroll', onScroll, true);
    };
  }, [menuPos]);

  return html`<div className=${'pl-sl-item' + (isHighlighted ? ' is-hl' : '')}>
    <div
      className=${'pl-sl-row' + (entry.snippet ? ' has-code' : '')}
      onClick=${entry.snippet ? onToggleExpand : undefined}
    >
      <span className="pl-sl-ico" style=${{ '--ic': icoColor }} title=${kindLabel} aria-hidden="true">
        <${Ic} n=${icoName} s=${14} />
      </span>

      <div className="pl-mid">
        <div className="pl-title-line">
          <span className="pl-t">${entry.title}</span>
          ${entry.isPinned &&
          html`<span className="pl-sl-pin-mark" title="Bookmarked">
            <${Ic} n="star" s=${11} f=${true} />
          </span>`}
          ${entry.url && safeUrl(entry.url, { allowMailto: false }) &&
          html`<a
            className="pl-sl-domain"
            href=${safeUrl(entry.url, { allowMailto: false })}
            target="_blank"
            rel="noopener noreferrer"
            title=${entry.url}
            onClick=${(e) => e.stopPropagation()}
          >
            <span>${linkDisplayHost(entry.url) || entry.url}</span>
            <${Ic} n="openx" s=${10} />
          </a>`}
          ${firstCodeLine &&
          html`<button
            type="button"
            className=${'pl-sl-code-pill' + (isExpanded ? ' on' : '')}
            title=${isExpanded ? 'Hide code snippet' : 'Preview code snippet'}
            onClick=${(e) => {
              e.stopPropagation();
              onToggleExpand && onToggleExpand();
            }}
          >
            <span>${firstCodeLine}</span>
            <span className="pl-sl-code-chev" aria-hidden="true"><${Ic} n="chev" s=${10} /></span>
          </button>`}
        </div>
        ${(hasNotes || entry.linkedDoc) &&
        html`<div className="pl-title-line" style=${{ gap: 8 }}>
          ${hasNotes && html`<span className="pl-n">${entry.notes}</span>`}
          ${entry.linkedDoc &&
          onOpenStandard &&
          html`<button
            type="button"
            className="pl-doc-lk"
            onClick=${(e) => {
              e.stopPropagation();
              onOpenStandard(entry.linkedDoc.id);
            }}
          >
            <${Ic} n="doc" s=${10} />
            <span>${entry.linkedDoc.title}</span>
          </button>`}
        </div>`}
      </div>

      <div className="pl-meta pl-sl-meta" onClick=${(e) => e.stopPropagation()}>
        <span className="pl-sl-kind">${kindLabel}</span>
        ${entry.source === 'team'
          ? html`<span className="pl-sl-badge is-team">
              Team${entry.project && entry.project !== 'General' ? ` · ${entry.project}` : ''}
            </span>`
          : entry.isSharedWithMe
          ? html`<span className="pl-sl-badge" title=${entry.ownerEmail || ''}>
              From ${(entry.ownerEmail || 'team').split('@')[0]}
            </span>`
          : html`<span className="pl-sl-badge is-mine">
              Mine${entry.project && entry.project !== 'General' ? ` · ${entry.project}` : ''}${entry.sharedCnt ? ` · ${entry.sharedCnt}` : ''}
            </span>`}

        ${entry.snippet
          ? html`<button
              type="button"
              className=${'pl-mv-btn' + (isCopied ? ' is-copied' : '')}
              onClick=${onCopy}
            >
              ${isCopied ? 'Copied!' : 'Copy'}
            </button>`
          : entry.url && safeUrl(entry.url, { allowMailto: false })
          ? html`<a
              className="pl-mv-btn"
              href=${safeUrl(entry.url, { allowMailto: false })}
              target="_blank"
              rel="noopener noreferrer"
            >
              Open ↗
            </a>`
          : entry.source === 'team' && onOpenStandard
          ? html`<button
              type="button"
              className="pl-mv-btn"
              onClick=${() => onOpenStandard(entry.rawId)}
            >
              Open ↗
            </button>`
          : null}

        ${hasSecondaryMenu &&
        html`<button
          ref=${moreBtnRef}
          type="button"
          className=${'pl-sl-ibtn pl-sl-more' + (menuPos ? ' on' : '')}
          title="More actions"
          aria-label="More actions"
          aria-haspopup="menu"
          aria-expanded=${Boolean(menuPos)}
          onClick=${(e) => {
            e.stopPropagation();
            openMenu();
          }}
        >
          <${Ic} n="more" s=${14} />
        </button>`}
      </div>
    </div>

    ${entry.snippet &&
    isExpanded &&
    html`<div className="pl-sl-drawer" onClick=${(e) => e.stopPropagation()}>
      <pre className="pl-res-snip">${formatSnippetPreview(entry.snippet)}</pre>
    </div>`}

    ${portalRoot &&
    menuPos &&
    createPortal(
      html`<div
        ref=${moreMenuRef}
        className="asel-menu pl-sl-menu"
        role="menu"
        style=${{
          left: `${menuPos.left}px`,
          top: menuPos.top !== null ? `${menuPos.top}px` : 'auto',
          bottom: menuPos.bottom !== null ? `${menuPos.bottom}px` : 'auto',
        }}
        onClick=${(e) => e.stopPropagation()}
      >
        ${entry.snippet &&
        onToggleExpand &&
        html`<button
          type="button"
          className="asel-opt"
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onToggleExpand();
          }}
        >
          <span className="asel-ck"><${Ic} n="code" s=${13} /></span>
          <span className="asel-tx"><span>${isExpanded ? 'Hide code' : 'Preview code'}</span></span>
        </button>`}

        ${copyTxt &&
        onCopy &&
        html`<button
          type="button"
          className="asel-opt"
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onCopy();
          }}
        >
          <span className="asel-ck"><${Ic} n="dup" s=${13} /></span>
          <span className="asel-tx">
            <span>${entry.snippet ? 'Copy code' : entry.url ? 'Copy link' : 'Copy text'}</span>
          </span>
        </button>`}

        ${entry.snippet &&
        entry.url &&
        safeUrl(entry.url, { allowMailto: false }) &&
        html`<a
          className="asel-opt"
          role="menuitem"
          href=${safeUrl(entry.url, { allowMailto: false })}
          target="_blank"
          rel="noopener noreferrer"
          onClick=${() => setMenuPos(null)}
        >
          <span className="asel-ck"><${Ic} n="openx" s=${13} /></span>
          <span className="asel-tx"><span>Open URL</span></span>
        </a>`}

        ${onOpenStandard &&
        entry.source === 'team' &&
        html`<button
          type="button"
          className="asel-opt"
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onOpenStandard(entry.rawId);
          }}
        >
          <span className="asel-ck"><${Ic} n="doc" s=${13} /></span>
          <span className="asel-tx"><span>Open Standard</span></span>
        </button>`}

        ${onTogglePin &&
        html`<button
          type="button"
          className=${'asel-opt' + (entry.isPinned ? ' is-pin' : '')}
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onTogglePin();
          }}
        >
          <span className="asel-ck"><${Ic} n="star" s=${13} f=${entry.isPinned} /></span>
          <span className="asel-tx"><span>${entry.isPinned ? 'Remove bookmark' : 'Bookmark'}</span></span>
        </button>`}

        ${onInspect &&
        html`<button
          type="button"
          className="asel-opt"
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onInspect();
          }}
        >
          <span className="asel-ck"><${Ic} n="inspector" s=${13} /></span>
          <span className="asel-tx"><span>Inspect properties</span></span>
        </button>`}

        ${onEdit &&
        html`<button
          type="button"
          className="asel-opt"
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onEdit();
          }}
        >
          <span className="asel-ck"><${Ic} n="pencil" s=${13} /></span>
          <span className="asel-tx"><span>Edit…</span></span>
        </button>`}

        ${onShare &&
        html`<button
          type="button"
          className="asel-opt"
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onShare();
          }}
        >
          <span className="asel-ck"><${Ic} n="teams" s=${13} /></span>
          <span className="asel-tx"><span>Share with teammates…</span></span>
        </button>`}

        ${onSuggestToTeam &&
        html`<button
          type="button"
          className="asel-opt"
          role="menuitem"
          onClick=${() => {
            setMenuPos(null);
            onSuggestToTeam();
          }}
        >
          <span className="asel-ck"><${Ic} n="swap" s=${13} /></span>
          <span className="asel-tx"><span>Submit to Team KB</span></span>
        </button>`}

        ${onDelete &&
        html`<${Fragment}>
          <div className="pl-menu-div" />
          <button
            type="button"
            className="asel-opt danger"
            role="menuitem"
            onClick=${() => {
              setMenuPos(null);
              onDelete();
            }}
          >
            <span className="asel-ck"><${Ic} n="trash" s=${13} /></span>
            <span className="asel-tx"><span>Delete</span></span>
          </button>
        </${Fragment}>`}
      </div>`,
      portalRoot
    )}
  </div>`;
}

export function ResourceShareModal({ shareTarget, onClose, users = [], currentEmail = '', onShareResource }) {
  const [shareEmails, setShareEmails] = useState([]);
  const [shareBusy, setShareBusy] = useState(false);

  useEffect(() => {
    setShareEmails(Array.isArray(shareTarget?.sharedWithEmails) ? shareTarget.sharedWithEmails : []);
    setShareBusy(false);
  }, [shareTarget?.id]);

  const portalRoot = typeof document !== 'undefined' ? document.body : null;
  if (!portalRoot || !shareTarget) return null;

  const myEmailLower = String(currentEmail || '').trim().toLowerCase();
  const teammates = (users || []).filter(
    (u) => u && u.email && String(u.email).trim().toLowerCase() !== myEmailLower && u.role !== 'Guest'
  );

  const toggleShareEmail = (em) => {
    const low = String(em || '').trim().toLowerCase();
    if (!low) return;
    setShareEmails((prev) => (prev.includes(low) ? prev.filter((x) => x !== low) : [...prev, low]));
  };

  const commitShare = async () => {
    if (!onShareResource || shareBusy) return;
    setShareBusy(true);
    try {
      await onShareResource(shareTarget, shareEmails);
      onClose && onClose();
    } finally {
      setShareBusy(false);
    }
  };

  return createPortal(
    html`<div
      className="qc-ov"
      onClick=${(e) => {
        if (e.target === e.currentTarget && !shareBusy && onClose) onClose();
      }}
    >
      <div className="qc-sheet" role="dialog" aria-modal="true" aria-label="Share resource with teammates">
        <div className="qc-sh">
          <button
            type="button"
            className="qc-sh-cancel"
            disabled=${shareBusy}
            onClick=${() => onClose && onClose()}
          >
            Cancel
          </button>
          <b>Share Script / Link</b>
          <button
            type="button"
            className="btn sm p qc-sh-save"
            disabled=${shareBusy}
            onClick=${commitShare}
          >
            ${shareBusy ? 'Saving…' : 'Done'}
          </button>
        </div>

        <div className="pl-sheet-foot">
          Sharing “${shareTarget.title}” makes a copy appear directly in selected teammates' Scripts & Links hub.
        </div>

        <div className="qc-cell">
          ${teammates.length > 0
            ? teammates.map((u) => {
                const em = String(u.email).toLowerCase();
                const isSel = shareEmails.includes(em);
                return html`<button
                  key=${em}
                  type="button"
                  className="pl-share-row"
                  onClick=${() => toggleShareEmail(em)}
                >
                  <span className="pl-share-row-l">
                    <span className="pl-share-av">
                      ${safeUrl(u.avatar, { allowMailto: false, allowDataImage: true })
                        ? html`<img src=${safeUrl(u.avatar, { allowMailto: false, allowDataImage: true })} alt="" />`
                        : (u.name || em).slice(0, 2).toUpperCase()}
                    </span>
                    <span className="pl-share-meta">
                      <b>${u.name || em}</b>
                      <span>${em}${u.role ? ` · ${u.role}` : ''}</span>
                    </span>
                  </span>
                  <span style=${{ color: isSel ? 'var(--blue)' : 'var(--sub)' }}>
                    ${isSel ? html`<${Ic} n="check" s=${15} />` : 'Add'}
                  </span>
                </button>`;
              })
            : html`<div style=${{ padding: '16px 14px', fontSize: 13.5, color: 'var(--sub)' }}>
                No other workspace members found yet.
              </div>`}
        </div>
      </div>
    </div>`,
    portalRoot
  );
}
