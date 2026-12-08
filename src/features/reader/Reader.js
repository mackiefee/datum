import { createPortal } from 'react-dom';
import { html, Fragment, useState, useMemo, useEffect, useRef } from '../../lib/react.js';
import { ST, TY, STG, DC, can, normRole } from '../../config/constants.js';
import { byId } from '../../data/spaces.js';
import { TPL } from '../../data/templates.js';
import { fmt, days } from '../../utils/format.js';
import { esc, plain, md, ewTx, ewMd } from '../../utils/markdown.js';
import { safeUrl, sanitizeHtml } from '../../utils/sanitize.js';

const linkIdOf = (l) =>
  Array.isArray(l) ? Number(l[0]) : l && typeof l === 'object' ? Number(l.to ?? l.id) : Number(l);
import { shrink, docxImport } from '../../utils/docx.js';
import { Ic } from '../../components/Icon.js';
import { Pill, VisPill } from '../../components/Badge.js';
import { ActionMenuButton, Select } from '../../components/Select.js';
import { db } from '../../lib/db.js';
import { edgeClient } from '../../lib/edgeClient.js';
import { NEWS_CATEGORIES } from '../../config/newsCategories.js';
import { NEWS_TPL, estimateReadTime, extractLinkedDocIds, htmlToNewsMarkdown, resolveMediaUrl } from '../../utils/newsMarkdown.js';
import { ArticleBlocksView } from '../feed/ArticleBlocksView.js';
import { EW_TBL, EW_SL, EW_CL, TURN, BLOCK_LABELS, TEXT_COLORS, HL_COLORS, AI_ACTIONS, BlockGlyph } from '../editor/editorConfig.js';
import { LocalImpactGraph } from '../graph/LocalImpactGraph.js';
import { ChatMessages } from '../../components/ChatMessages.js';

function clampMenuPos(x, y, width, estHeight) {
  if (typeof window === 'undefined') return { left: x, top: y };
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const left = Math.max(10, Math.min(x, vw - width - 10));
  const fitsBelow = y + estHeight <= vh - 12;
  if (fitsBelow) return { left, top: Math.max(10, y) };
  const above = y - estHeight - 10;
  return { left, top: Math.max(10, above > 10 ? above : vh - Math.min(estHeight, vh - 20) - 10) };
}

export function Reader(p) {
  const { r, res, imgs, tree, userName } = p;
  const isNews = r.type === 'news';
  const isGuest = normRole(p.role) === 'Guest';
  const cat = isNews ? null : byId(r.node, tree);
  const canEditItem = Boolean(can.edit(p.role, r, cat, userName));
  const [readLock, setReadLock] = useState(false);
  const isEditing = canEditItem && !readLock;
  const canPublishCat = can.status(p.role, cat, userName);
  const initialBodyText = useMemo(
    () => r.body || (isNews && r.bodyHtml ? htmlToNewsMarkdown(r.bodyHtml) : ''),
    [r.id, isNews, r.body, r.bodyHtml]
  );

  // Guest redaction for internal attachments
  const bodyToRender = useMemo(() => {
    if (!isGuest) return initialBodyText;
    return initialBodyText.replace(/!\[([^\]]*)\]\(img:(\w+)\)/g, (full, caption, id) =>
      (r.publicAttachments || []).includes(id) ? full : `> [!note] Internal attachment omitted (${caption || id})`
    );
  }, [initialBodyText, isGuest, r.publicAttachments]);

  const m = useMemo(() => md(bodyToRender, imgs, (p.chk && p.chk[r.id]) || []), [bodyToRender, imgs, p.chk, r.id]);

  // Unified page states
  const [titleVal, setTitleVal] = useState(r.title || '');
  const [descVal, setDescVal] = useState(r.desc || '');
  const [urlVal, setUrlVal] = useState(r.url || '');
  const [newTag, setNewTag] = useState('');
  const [addingTag, setAddingTag] = useState(false);
  const [sourceMode, setSourceMode] = useState(false);
  const [sourceText, setSourceText] = useState(initialBodyText);
  const [emp, setEmp] = useState(!initialBodyText.trim());
  const [liveToc, setLiveToc] = useState(m.toc);
  const [coverUrlBar, setCoverUrlBar] = useState(false);
  const [coverDraft, setCoverDraft] = useState('');

  // Editor floating UI states (all portaled to document.body)
  const [fb, setFb] = useState(null);
  const [fbPop, setFbPop] = useState(null);
  const [fa, setFa] = useState({});
  const [curBlkLabel, setCurBlkLabel] = useState('Text');
  const [curBlkKey, setCurBlkKey] = useState('p');
  const [sl, setSl] = useState(null);
  const [wiki, setWiki] = useState(null);
  const [hd, setHd] = useState(null);
  const [bm, setBm] = useState(null);

  // Embedded Ask AI state (shares unified multi-turn threads with Space)
  const [readerChatOpen, setReaderChatOpen] = useState(false);
  const [readerChatScope, setReaderChatScope] = useState('doc'); // 'doc' | 'all'
  const [readerChatInput, setReaderChatInput] = useState('');
  const readerChatEndRef = useRef(null);

  const poolById = useMemo(() => new Map((res || []).map((item) => [item.id, item])), [res]);
  const activeChat = useMemo(
    () => (p.activeChatId && p.chats ? p.chats.find((c) => c.id === p.activeChatId) || null : null),
    [p.chats, p.activeChatId]
  );

  useEffect(() => {
    if (readerChatOpen && activeChat && readerChatEndRef.current) {
      readerChatEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, [readerChatOpen, activeChat?.id, activeChat?.messages?.length]);

  useEffect(() => {
    const secId = p.initialSection && p.initialSection.sectionId;
    if (!secId) return undefined;
    let flashTimer = 0;
    const scrollTimer = setTimeout(() => {
      const el = document.getElementById(secId);
      if (!el) return;
      clickLockRef.current = Date.now() + 700;
      setAct(secId);
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      el.classList.remove('rd-sec-flash');
      void el.offsetWidth;
      el.classList.add('rd-sec-flash');
      flashTimer = setTimeout(() => el.classList.remove('rd-sec-flash'), 2200);
    }, 90);
    return () => {
      clearTimeout(scrollTimer);
      clearTimeout(flashTimer);
    };
  }, [r.id, p.initialSection?.sectionId, p.initialSection?.n]);
  const [dp, setDp] = useState(null);
  const [tb, setTb] = useState(null);
  const [lk, setLk] = useState(null);
  const [ib, setIb] = useState(false);
  const [lasso, setLasso] = useState(null);
  const [selCount, setSelCount] = useState(0);
  const [figAct, setFigAct] = useState(null);

  // Reading / scroll states
  const [pg, setPg] = useState(0);
  const [act, setAct] = useState('');
  const [zm, setZm] = useState(null);

  // Sync state
  const [syncState, setSyncState] = useState('Saved');

  // Refs
  const root = useRef(null);
  const wrap = useRef(null);
  const titleRef = useRef(null);
  const drag = useRef(null);
  const lt = useRef(0);
  const selR = useRef(null);
  const tocK = useRef('');
  const fi = useRef(null);
  const dx = useRef(null);
  const covRef = useRef(null);
  const loc = useRef({});
  const clickLockRef = useRef(0);
  const lastRecBucketRef = useRef({ key: '' });
  const lastBodyRef = useRef(initialBodyText);
  const autoSaveTimerRef = useRef(null);
  const inlinePatchTimerRef = useRef(null);
  const pendingInlinePatchRef = useRef({});
  const pendingBodyRef = useRef(null);
  const scrollRafRef = useRef(0);
  const pgRef = useRef(0);
  const actRef = useRef('');
  const activeFieldRef = useRef(null);
  const rRef = useRef(r);
  rRef.current = r;

  const closeMenus = (except) => {
    if (except !== 'sl') setSl(null);
    if (except !== 'wiki') setWiki(null);
    if (except !== 'bm') setBm(null);
    if (except !== 'lk') setLk(null);
    if (except !== 'fbPop') setFbPop(null);
    if (except !== 'figAct') setFigAct(null);
  };

  // Reset local buffers when switching document id
  useEffect(() => {
    setTitleVal(r.title || '');
    setDescVal(r.desc || '');
    setUrlVal(r.url || '');
    setSourceText(initialBodyText);
    setSourceMode(false);
    setReadLock(false);
    setCoverUrlBar(false);
    setCoverDraft('');
    closeMenus();
    setFb(null);
    setSelCount(0);
    setSyncState('Saved');
    lastBodyRef.current = initialBodyText;
    if (canEditItem && !(r.title || '').trim() && !initialBodyText.trim()) {
      setTimeout(() => titleRef.current && titleRef.current.focus(), 40);
    }
  }, [r.id]);

  useEffect(() => {
    if (activeFieldRef.current !== 'title') setTitleVal(r.title || '');
  }, [r.title]);
  useEffect(() => {
    if (activeFieldRef.current !== 'desc') setDescVal(r.desc || '');
  }, [r.desc]);
  useEffect(() => {
    if (activeFieldRef.current !== 'url') setUrlVal(r.url || '');
  }, [r.url]);

  const blockTypeOf = (el) => {
    if (!el) return 'p';
    if (el.hasAttribute && el.hasAttribute('data-blk')) return el.getAttribute('data-blk');
    const tag = el.tagName;
    if (tag === 'H1') return 'h1';
    if (tag === 'H2') return 'h2';
    if (tag === 'H3') return 'h3';
    if (tag === 'PRE') return 'code';
    if (tag === 'DETAILS') return 'tgl';
    if (tag === 'OL') return 'ol';
    if (tag === 'UL') return el.querySelector('li.ck') ? 'ck' : 'ul';
    if (tag === 'BLOCKQUOTE') {
      const k = ['note', 'tip', 'warn'].find((c) => el.classList.contains(c));
      return k || 'quote';
    }
    return 'p';
  };

  const toDom = (s) => {
    const d = document.createElement('div');
    d.innerHTML = sanitizeHtml(md(s || '', { ...imgs, ...loc.current }).h) || '<p><br></p>';
    // Ensure accidental literal leading # prefixes on headings are stripped cleanly
    d.querySelectorAll('h1,h2,h3').forEach((h) => {
      if (h.firstChild && h.firstChild.nodeType === 3) {
        h.firstChild.data = h.firstChild.data.replace(/^#{1,3}\s+/, '');
      }
    });
    d.querySelectorAll('figure').forEach((f) => {
      f.contentEditable = 'false';
      const im = f.querySelector('img');
      if (im) im.draggable = false;
      let c = f.querySelector('figcaption');
      if (!c) {
        c = document.createElement('figcaption');
        f.appendChild(c);
      }
      c.contentEditable = 'true';
    });
    d.querySelectorAll('blockquote').forEach((q) => {
      const b = q.querySelector('b');
      b && (b.contentEditable = 'false');
      const x = document.createElement('div');
      [...q.childNodes].forEach((c) => {
        if (c !== b) x.appendChild(c);
      });
      if (!x.textContent) x.innerHTML = '<br>';
      q.appendChild(x);
    });
    d.querySelectorAll('details.tgl').forEach((dt) => {
      const sm = dt.querySelector('summary');
      const dv = dt.querySelector('.tgl-b');
      if (sm) sm.contentEditable = 'true';
      if (dv) dv.contentEditable = 'true';
    });
    d.querySelectorAll('.ed-cards, .ed-qcard, .ed-qa').forEach((blk) => {
      blk.contentEditable = 'false';
      blk.querySelectorAll('.ed-card-dot, .ed-card-rm, .ed-card-add, .ed-q-mark, .ed-qa-badge').forEach((ch) => {
        ch.contentEditable = 'false';
      });
      blk.querySelectorAll('.ed-card-t, .ed-card-d, .ed-q-author, .ed-q-role, .ed-q-body, .ed-qa-q, .ed-qa-a').forEach((ed) => {
        ed.contentEditable = 'true';
      });
    });
    d.querySelectorAll('td,th').forEach((c) => {
      if (!c.textContent) c.textContent = '\u200b';
    });
    return d;
  };

  const refreshTocFromDom = (elRoot) => {
    if (!elRoot) return;
    const hs = [...elRoot.querySelectorAll('h1,h2,h3')];
    const tc = hs
      .map((h, idx) => {
        const sid = 's' + idx;
        if (h.id !== sid) h.id = sid;
        return {
          id: sid,
          t: h.textContent.replace(/^#{1,3}\s+/, '').trim(),
          l: h.tagName === 'H3' ? 3 : 2,
        };
      })
      .filter((x) => x.t);
    const k = JSON.stringify(tc);
    if (k !== tocK.current) {
      tocK.current = k;
      setLiveToc(tc);
    }
  };

  const up = (sel) => {
    const s = getSelection();
    if (!s || !s.rangeCount) return null;
    const n = s.anchorNode;
    const e = n && (n.nodeType === 1 ? n : n.parentElement);
    const rEl = root.current;
    return e && rEl && rEl.contains(e) ? e.closest(sel) : null;
  };

  const blockOf = () => {
    const s = getSelection();
    const rEl = root.current;
    if (!s || !s.rangeCount || !rEl) return null;
    let n = s.anchorNode;
    while (n && n.parentNode !== rEl) n = n.parentNode;
    return n && n.nodeType === 1 ? n : null;
  };

  const caret = (e, end) => {
    if (!e) return;
    try {
      const rg = document.createRange();
      rg.selectNodeContents(e);
      rg.collapse(!end);
      const s = getSelection();
      s.removeAllRanges();
      s.addRange(rg);
      const ceHost = e.closest ? e.closest('[contenteditable="true"]') : null;
      (ceHost || root.current) && (ceHost || root.current).focus();
    } catch (err) {}
  };

  const commitInlinePatch = (patch, options = {}) => {
    if (!p.onInlineUpdate || !rRef.current) return;
    const enriched =
      isNews && patch.body !== undefined
        ? {
            ...patch,
            bodyFormat: 'markdown',
            bodyHtml: '',
            readTime: rRef.current.feedKind === 'update' ? 'Quick update' : estimateReadTime(patch.body),
            linkedDocIds: extractLinkedDocIds(patch.body),
          }
        : patch;
    if (enriched.body !== undefined) {
      lastBodyRef.current = enriched.body;
      setSourceText(enriched.body);
    }
    p.onInlineUpdate(rRef.current.id, enriched, options);
  };

  const flushPendingReaderSaves = () => {
    clearTimeout(inlinePatchTimerRef.current);
    if (Object.keys(pendingInlinePatchRef.current).length > 0) {
      const metaPatch = pendingInlinePatchRef.current;
      pendingInlinePatchRef.current = {};
      commitInlinePatch(metaPatch, { silent: true });
    }
    clearTimeout(autoSaveTimerRef.current);
    if (pendingBodyRef.current !== null) {
      const nextBody = pendingBodyRef.current;
      pendingBodyRef.current = null;
      commitInlinePatch({ body: nextBody }, { silent: true });
      setSyncState('Saved');
    }
  };

  const scheduleInlineMetaPatch = (patch) => {
    Object.assign(pendingInlinePatchRef.current, patch);
    setSyncState('Saving…');
    clearTimeout(inlinePatchTimerRef.current);
    inlinePatchTimerRef.current = setTimeout(() => {
      const nextPatch = pendingInlinePatchRef.current;
      pendingInlinePatchRef.current = {};
      if (Object.keys(nextPatch).length > 0) {
        commitInlinePatch(nextPatch, { silent: true });
      }
      if (pendingBodyRef.current === null) setSyncState('Saved');
    }, 450);
  };

  const scheduleAutoSave = (nextBody) => {
    pendingBodyRef.current = nextBody;
    setSyncState('Saving…');
    clearTimeout(autoSaveTimerRef.current);
    autoSaveTimerRef.current = setTimeout(() => {
      const bodyToSave = pendingBodyRef.current;
      pendingBodyRef.current = null;
      if (bodyToSave !== null) {
        commitInlinePatch({ body: bodyToSave }, { silent: true });
      }
      setSyncState('Saved');
    }, 650);
  };

  const sync = () => {
    const rEl = root.current;
    if (!rEl) return;
    const last = rEl.lastElementChild;
    if (
      !last ||
      /^(FIGURE|TABLE|HR|PRE|BLOCKQUOTE|DETAILS)$/.test(last.tagName) ||
      last.classList.contains('tw') ||
      (last.hasAttribute && last.hasAttribute('data-blk'))
    ) {
      rEl.insertAdjacentHTML('beforeend', '<p><br></p>');
    }
    refreshTocFromDom(rEl);
    setEmp(!rEl.textContent.trim() && !rEl.querySelector('img,table,hr,details,[data-blk]'));
    const nextMd = ewMd(rEl, { ...imgs, ...loc.current });
    if (nextMd !== lastBodyRef.current) {
      lastBodyRef.current = nextMd;
      setSourceText(nextMd);
      scheduleAutoSave(nextMd);
    }
  };

  const loadDom = (s) => {
    const rEl = root.current;
    if (!rEl) return;
    rEl.innerHTML = toDom(s).innerHTML;
    refreshTocFromDom(rEl);
    setEmp(!rEl.textContent.trim() && !rEl.querySelector('img,table,hr,details,[data-blk]'));
  };

  useEffect(() => {
    if (!isEditing || sourceMode) return;
    try {
      document.execCommand('defaultParagraphSeparator', false, 'p');
    } catch (e) {}
    loadDom(initialBodyText);
  }, [r.id, isEditing, sourceMode]);

  useEffect(() => {
    if (!isEditing || sourceMode) return;
    if (initialBodyText !== lastBodyRef.current && root.current) {
      lastBodyRef.current = initialBodyText;
      setSourceText(initialBodyText);
      loadDom(initialBodyText);
    }
  }, [initialBodyText, isEditing, sourceMode]);

  useEffect(() => {
    const onHide = () => {
      if (typeof document === 'undefined' || document.visibilityState === 'hidden') flushPendingReaderSaves();
    };
    window.addEventListener('pagehide', flushPendingReaderSaves);
    window.addEventListener('beforeunload', flushPendingReaderSaves);
    document.addEventListener('visibilitychange', onHide);
    return () => {
      window.removeEventListener('pagehide', flushPendingReaderSaves);
      window.removeEventListener('beforeunload', flushPendingReaderSaves);
      document.removeEventListener('visibilitychange', onHide);
      flushPendingReaderSaves();
    };
  }, [r.id]);

  const topBlockOf = (node) => {
    const rEl = root.current;
    if (!rEl || !node) return null;
    let n = node.nodeType === 1 ? node : node.parentNode;
    while (n && n.parentNode !== rEl) n = n.parentNode;
    return n && n.parentNode === rEl && n.nodeType === 1 ? n : null;
  };

  const getSelBlocks = () => {
    const rEl = root.current;
    return rEl ? [...rEl.querySelectorAll(':scope > .ewb-sel')] : [];
  };

  const clearSelBlocks = () => {
    const rEl = root.current;
    if (!rEl) return;
    const els = rEl.querySelectorAll(':scope > .ewb-sel');
    if (els.length) {
      els.forEach((x) => x.classList.remove('ewb-sel'));
      setSelCount(0);
    }
  };

  const applySelRange = (blocks) => {
    const rEl = root.current;
    if (!rEl) return;
    const set = new Set(blocks);
    [...rEl.children].forEach((ch) => {
      if (set.has(ch)) ch.classList.add('ewb-sel');
      else ch.classList.remove('ewb-sel');
    });
    setSelCount(set.size);
    if (set.size >= 1) {
      const first = [...set][0];
      const bRect = first.getBoundingClientRect();
      setFb({
        x: Math.min(Math.max(bRect.left + bRect.width / 2, 180), innerWidth - 180),
        y: Math.max(bRect.top - 48, 56),
        multi: true,
        count: set.size,
      });
    } else {
      setFb(null);
    }
  };

  // Selectionchange for floating Bubble Toolbar, Multi-Block Selection & Table Toolbar
  useEffect(() => {
    if (!isEditing || sourceMode) {
      setFb(null);
      setFbPop(null);
      setTb(null);
      setFigAct(null);
      clearSelBlocks();
      return;
    }
    const f = () => {
      const rEl = root.current;
      const s = getSelection();
      if (!rEl || !s || !s.rangeCount || !rEl.contains(s.anchorNode)) {
        if (!getSelBlocks().length) setFb(null);
        setTb(null);
        return;
      }
      rEl.querySelectorAll('.ewc').forEach((x) => x.classList.remove('ewc'));
      const cb = blockOf();
      cb && /^(P|H[1-3])$/.test(cb.tagName) && cb.classList.add('ewc');
      if (cb) {
        const bk = blockTypeOf(cb);
        setCurBlkKey(bk);
        setCurBlkLabel(BLOCK_LABELS[bk] || 'Text');
      }

      const tt = up('table');
      if (tt) {
        const q = tt.getBoundingClientRect();
        setTb({
          x: Math.min(Math.max(q.left + q.width / 2, 190), innerWidth - 190),
          y: Math.max(q.top - 46, 56),
        });
      } else {
        setTb(null);
      }

      if (s.isCollapsed || up('figure')) {
        if (!getSelBlocks().length) setFb(null);
        return;
      }

      // Cross-block mouse drag detection -> highlight entire spanned blocks cleanly
      const bA = topBlockOf(s.anchorNode);
      const bF = topBlockOf(s.focusNode);
      if (bA && bF && bA !== bF) {
        const ch = [...rEl.children];
        const i1 = ch.indexOf(bA);
        const i2 = ch.indexOf(bF);
        if (i1 >= 0 && i2 >= 0) {
          applySelRange(ch.slice(Math.min(i1, i2), Math.max(i1, i2) + 1));
          return;
        }
      }
      clearSelBlocks();

      const qs = (c) => {
        try {
          return document.queryCommandState(c);
        } catch (e) {
          return false;
        }
      };
      const mk = up('mark');
      const spC = up('span[data-c]');
      const nf = {
        b: qs('bold'),
        i: qs('italic'),
        u: qs('underline'),
        s: qs('strikeThrough'),
        c: !!up('code'),
        h: mk ? mk.getAttribute('data-hl') || 'yellow' : '',
        tc: spC ? spC.getAttribute('data-c') || 'default' : 'default',
        al: (cb && cb.style && cb.style.textAlign) || 'left',
        a: !!up('a'),
      };
      setFa((o) => (JSON.stringify(o) === JSON.stringify(nf) ? o : nf));
      const rg = s.getRangeAt(0);
      selR.current = rg.cloneRange();
      const b = rg.getBoundingClientRect();
      const half = Math.min(285, Math.floor(innerWidth / 2) - 10);
      b.width || b.height
        ? setFb({
            x: Math.min(Math.max(b.left + b.width / 2, half), innerWidth - half),
            y: Math.max(b.top - 48, 56),
            multi: false,
          })
        : setFb(null);
    };
    document.addEventListener('selectionchange', f);
    return () => document.removeEventListener('selectionchange', f);
  }, [isEditing, sourceMode, r.id]);

  // Dismiss portaled menus & multi-block selection on outside click
  useEffect(() => {
    if (!lk) return;
    const f = (e) => {
      if (!e.target.closest || !e.target.closest('.ewlk')) setLk(null);
    };
    document.addEventListener('mousedown', f);
    return () => document.removeEventListener('mousedown', f);
  }, [!!lk]);

  useEffect(() => {
    if (!bm) return;
    const f = (e) => {
      if (!e.target.closest || !e.target.closest('.ewbm')) setBm(null);
    };
    document.addEventListener('mousedown', f);
    return () => document.removeEventListener('mousedown', f);
  }, [bm]);

  useEffect(() => {
    if (!fbPop) return;
    const f = (e) => {
      if (!e.target.closest || (!e.target.closest('.ewf-pop') && !e.target.closest('.ewf'))) setFbPop(null);
    };
    document.addEventListener('mousedown', f);
    return () => document.removeEventListener('mousedown', f);
  }, [fbPop]);

  useEffect(() => {
    if (!figAct) return;
    const f = (e) => {
      if (!e.target.closest || (!e.target.closest('.ew-figbar') && !e.target.closest('figure'))) setFigAct(null);
    };
    document.addEventListener('mousedown', f);
    return () => document.removeEventListener('mousedown', f);
  }, [figAct]);

  useEffect(() => {
    if (!selCount) return;
    const f = (e) => {
      if (
        e.target.closest &&
        (e.target.closest('.ewf') || e.target.closest('.ewbm') || e.target.closest('.ewh') || e.target.closest('.ew-lasso'))
      ) {
        return;
      }
      if (!e.shiftKey) {
        clearSelBlocks();
        setFb(null);
      }
    };
    document.addEventListener('mousedown', f);
    return () => document.removeEventListener('mousedown', f);
  }, [selCount]);

  useEffect(() => {
    const e = document.querySelector('.ewsl button.on');
    e && e.scrollIntoView({ block: 'nearest' });
  }, [sl && sl.i]);

  // Editor commands
  const exec = (c, v) => {
    root.current && root.current.focus();
    document.execCommand(c, false, v);
    sync();
  };
  const put = (h, sel) => {
    const rEl = root.current;
    const b = blockOf();
    const tp = document.createElement('template');
    tp.innerHTML = h;
    const f = tp.content;
    const first = f.firstElementChild;
    if (b && /^(P|DIV)$/.test(b.tagName) && !b.textContent.trim() && !b.querySelector('img')) b.replaceWith(f);
    else if (b) b.after(f);
    else rEl.appendChild(f);
    sync();
    if (first) {
      if (first.tagName === 'HR' && first.nextElementSibling) caret(first.nextElementSibling);
      else caret((sel && first.querySelector(sel)) || first);
    }
  };
  const fmtBlock = (k) => {
    const b = blockOf();
    if (b && b.tagName.toLowerCase() === k && k !== 'p') k = 'p';
    exec('formatBlock', '<' + k + '>');
  };
  const list = (k) => {
    root.current && root.current.focus();
    const li = up('li');
    const T = k === 'ol' ? 'OL' : 'UL';
    const c = k === 'ol' ? 'insertOrderedList' : 'insertUnorderedList';
    if (li && li.parentNode.tagName === T) {
      k === 'ck' ? li.classList.toggle('ck') : document.execCommand(c);
    } else {
      document.execCommand(c);
      const l2 = up('li');
      k === 'ck' && l2 && l2.classList.add('ck');
    }
    sync();
  };
  const call = (k) => {
    const b = blockOf();
    if (!b) return;
    if (b.tagName === 'BLOCKQUOTE') {
      if (b.classList.contains(k)) {
        const x = document.createElement('p');
        x.textContent = [...b.childNodes]
          .filter((n) => !(n.nodeType === 1 && n.tagName === 'B'))
          .map((n) => n.textContent)
          .join(' ')
          .replace(/\u200b/g, '');
        if (!x.textContent) x.innerHTML = '<br>';
        b.replaceWith(x);
        caret(x, true);
      } else {
        b.className = k;
        const bTag = b.querySelector('b');
        if (bTag) bTag.textContent = EW_CL[k];
      }
      sync();
      return;
    }
    if (!/^(P|DIV|H\d)$/.test(b.tagName)) return;
    const q = document.createElement('blockquote');
    q.className = k;
    q.innerHTML = '<b contenteditable="false">' + EW_CL[k] + '</b><div></div>';
    const d = q.lastChild;
    d.textContent = b.textContent;
    if (!d.textContent) d.innerHTML = '<br>';
    b.replaceWith(q);
    caret(d, true);
    sync();
  };
  const toggleB = () => {
    const b = blockOf();
    const dt = b && b.closest ? b.closest('details.tgl') : null;
    if (dt) {
      const pNode = document.createElement('p');
      pNode.textContent = dt.textContent.replace(/\u200b/g, '').trim() || '';
      if (!pNode.textContent) pNode.innerHTML = '<br>';
      dt.replaceWith(pNode);
      caret(pNode, true);
      sync();
      return;
    }
    const seed = b && /^(P|DIV|H\d)$/.test(b.tagName) ? b.textContent.trim() : '';
    const htmlStr = `<details class="tgl" open><summary contenteditable="true">${esc(seed || 'Toggle section title')}</summary><div class="tgl-b" contenteditable="true">Details hidden inside toggle…</div></details>`;
    if (b && /^(P|DIV|H\d)$/.test(b.tagName)) {
      const tp = document.createElement('template');
      tp.innerHTML = htmlStr;
      const node = tp.content.firstElementChild;
      b.replaceWith(node);
      caret(node.querySelector('summary'), true);
      sync();
    } else {
      put(htmlStr, 'summary');
    }
  };
  const codeB = () => {
    const b = blockOf();
    if (!b) return;
    if (b.tagName === 'PRE') {
      const x = document.createElement('p');
      x.textContent = ewTx(b);
      b.replaceWith(x);
      caret(x, true);
      sync();
      return;
    }
    const pr = document.createElement('pre');
    const c = document.createElement('code');
    c.textContent = b.textContent || '\n';
    pr.appendChild(c);
    b.replaceWith(pr);
    caret(c, true);
    sync();
  };
  const restoreRange = () => {
    const s = getSelection();
    if (s && s.rangeCount && !s.isCollapsed && root.current && root.current.contains(s.anchorNode)) {
      selR.current = s.getRangeAt(0).cloneRange();
      return s.getRangeAt(0);
    }
    const rg = selR.current;
    if (!rg || !root.current || rg.collapsed) return null;
    root.current.focus();
    s.removeAllRanges();
    s.addRange(rg);
    return rg;
  };
  const wrapSelectionTag = (tagName) => {
    const rg = restoreRange();
    if (!rg) return;
    const existing = up(tagName);
    if (existing) existing.replaceWith(...existing.childNodes);
    else {
      const e = document.createElement(tagName);
      e.appendChild(rg.extractContents());
      rg.insertNode(e);
      selR.current = document.createRange();
      selR.current.selectNodeContents(e);
    }
    sync();
  };
  const applySpanAttr = (tag, attr, val, offVal) => {
    const rg = restoreRange();
    if (!rg) return;
    const s = getSelection();
    const frag = rg.extractContents();
    frag.querySelectorAll(tag).forEach((el) => el.replaceWith(...el.childNodes));
    const anc = up(tag);
    if (val === offVal && anc) {
      rg.insertNode(frag);
      if (!anc.textContent) anc.remove();
    } else if (val === offVal) {
      rg.insertNode(frag);
    } else {
      const el = document.createElement(tag);
      el.setAttribute(attr, val);
      el.appendChild(frag);
      rg.insertNode(el);
      const nr = document.createRange();
      nr.selectNodeContents(el);
      s.removeAllRanges();
      s.addRange(nr);
      selR.current = nr.cloneRange();
    }
    sync();
  };
  const applyTextColor = (colorKey) => {
    applySpanAttr('span', 'data-c', colorKey, 'default');
    setFa((o) => ({ ...o, tc: colorKey }));
  };
  const applyHighlight = (hlKey) => {
    applySpanAttr('mark', 'data-hl', hlKey, 'none');
    setFa((o) => ({ ...o, h: hlKey === 'none' ? '' : hlKey }));
  };
  const applyAlign = (al) => {
    const b = blockOf();
    if (!b || !/^(P|H[1-3])$/.test(b.tagName)) return;
    b.style.textAlign = al === 'left' ? '' : al;
    setFa((o) => ({ ...o, al }));
    sync();
  };
  const clearFormatting = () => {
    const rg = restoreRange();
    if (!rg) return;
    document.execCommand('removeFormat');
    const s = getSelection();
    if (s && s.rangeCount && !s.isCollapsed) {
      const r2 = s.getRangeAt(0);
      const frag = r2.extractContents();
      frag.querySelectorAll('code,mark,span[data-c],b,strong,i,em,u,s,strike,del').forEach((n) => n.replaceWith(...n.childNodes));
      r2.insertNode(frag);
    }
    const b = blockOf();
    if (b && b.style) b.style.textAlign = '';
    setFbPop(null);
    sync();
  };
  const applyAiAction = async (key) => {
    const rg = restoreRange();
    if (!rg) return;
    const targetRange = rg.cloneRange();
    const WORD_CH_RE = /[A-Za-z0-9\u0400-\u04FF_-]/;
    if (targetRange.startContainer && targetRange.startContainer.nodeType === 3) {
      const startTxt = targetRange.startContainer.nodeValue || '';
      let sOff = targetRange.startOffset;
      if (sOff > 0 && sOff < startTxt.length && WORD_CH_RE.test(startTxt[sOff - 1]) && WORD_CH_RE.test(startTxt[sOff])) {
        while (sOff > 0 && WORD_CH_RE.test(startTxt[sOff - 1])) sOff--;
        targetRange.setStart(targetRange.startContainer, sOff);
      }
    }
    if (targetRange.endContainer && targetRange.endContainer.nodeType === 3) {
      const endTxt = targetRange.endContainer.nodeValue || '';
      let eOff = targetRange.endOffset;
      if (eOff > 0 && eOff < endTxt.length && WORD_CH_RE.test(endTxt[eOff - 1]) && WORD_CH_RE.test(endTxt[eOff])) {
        while (eOff < endTxt.length && WORD_CH_RE.test(endTxt[eOff])) eOff++;
        targetRange.setEnd(targetRange.endContainer, eOff);
      }
    }
    const raw = targetRange.toString();
    const txt = raw.trim();
    if (!txt) return;
    const leadWs = (raw.match(/^\s*/) || [''])[0];
    const trailWs = (raw.match(/\s*$/) || [''])[0];
    setFbPop(null);
    if (key === 'code') {
      const el = document.createElement('code');
      el.textContent = txt;
      targetRange.deleteContents();
      targetRange.insertNode(el);
      if (trailWs) el.after(document.createTextNode(trailWs));
      if (leadWs) el.before(document.createTextNode(leadWs));
      selR.current = null;
      setFb(null);
      sync();
      p.flash && p.flash('Formatted as inline code');
      return;
    }
    p.flash && p.flash('Rewriting with AI…');
    const res = await edgeClient.ai({
      action: 'rewrite_selection',
      mode: key,
      selection: txt,
      docTitle: r?.title || '',
    });
    if (res && res.blocked) {
      p.flash && p.flash(res.error || 'AI rewrite unavailable');
      return;
    }
    let out = String(res?.text || '').trim();
    if (!out) {
      out = txt;
      if (key === 'improve') {
        out = txt
          .replace(/\s+/g, ' ')
          .replace(/\bshall be\b/gi, 'must be')
          .replace(/\bshould make sure to\b/gi, 'must')
          .replace(/^([a-z])/, (m, c) => c.toUpperCase());
        if (out.length > 25 && !/[.!?]$/.test(out)) out += '.';
      } else if (key === 'concise') {
        out = txt
          .replace(/\b(in order to|for the purpose of)\b/gi, 'to')
          .replace(/\b(please make sure that|please note that|it is recommended that|make sure that)\s+/gi, '')
          .replace(/\s+/g, ' ')
          .trim()
          .replace(/^([a-z])/, (m, c) => c.toUpperCase());
      } else if (key === 'action') {
        out = txt.replace(/^(we need to|users should|you should|please)\s+/i, '').trim();
        out = out.replace(/^([a-z])/, (m, c) => c.toUpperCase());
        if (!/^(Verify|Confirm|Check|Ensure|Submit|Review|Audit|Export|Configure|Run|Update)\b/.test(out)) {
          out = 'Verify ' + out.charAt(0).toLowerCase() + out.slice(1);
        }
      }
    }
    if (!root.current || !root.current.contains(targetRange.commonAncestorContainer)) return;
    const node = document.createTextNode(leadWs + out + trailWs);
    targetRange.deleteContents();
    targetRange.insertNode(node);
    const sel = getSelection();
    if (sel) {
      const after = document.createRange();
      after.setStartAfter(node);
      after.collapse(true);
      sel.removeAllRanges();
      sel.addRange(after);
    }
    selR.current = null;
    setFb(null);
    sync();
    p.flash && p.flash(res?.llm ? 'AI rewrote selection' : 'Updated selection');
  };
  const link = () => {
    closeMenus('lk');
    if (up('a')) {
      exec('unlink');
      return;
    }
    const rg = restoreRange();
    if (!rg) return;
    selR.current = rg.cloneRange();
    const b = rg.getBoundingClientRect();
    setLk({ x: Math.min(Math.max(b.left + b.width / 2, 180), innerWidth - 180), y: Math.max(b.top - 52, 56), v: '' });
  };
  const applyLink = (v) => {
    let u = (v || '').trim();
    if (u && !/^https?:\/\//i.test(u)) u = 'https://' + u;
    const rg = selR.current;
    setLk(null);
    if (!rg || !/^https?:\/\/[^\s.\/]+\.\S+/.test(u)) return;
    const s = getSelection();
    root.current && root.current.focus();
    s.removeAllRanges();
    s.addRange(rg);
    exec('createLink', u);
  };
  const addRow = (c) => {
    const tr = c.parentNode;
    const n = document.createElement('tr');
    [...tr.cells].forEach(() => {
      const d = document.createElement('td');
      d.textContent = '\u200b';
      n.appendChild(d);
    });
    tr.after(n);
    sync();
    return n;
  };
  const addCol = () => {
    const c = up('td,th');
    if (!c) return;
    const k = c.cellIndex;
    [...c.closest('table').rows].forEach((row) => {
      const x = row.cells[k];
      if (!x) return;
      const d = document.createElement(x.tagName);
      d.textContent = '\u200b';
      x.after(d);
    });
    sync();
  };
  const delRow = () => {
    const c = up('td,th');
    if (!c) return;
    const tEl = c.closest('table');
    tEl.rows.length < 2 ? delTbl() : (c.parentNode.remove(), sync());
  };
  const delCol = () => {
    const c = up('td,th');
    if (!c) return;
    const k = c.cellIndex;
    const tEl = c.closest('table');
    tEl.rows[0].cells.length < 2 ? delTbl() : ([...tEl.rows].forEach((row) => row.cells[k] && row.cells[k].remove()), sync());
  };
  const delTbl = () => {
    const c = up('table');
    if (!c) return;
    const w = c.closest('.tw') || c;
    const x = document.createElement('p');
    x.innerHTML = '<br>';
    w.replaceWith(x);
    caret(x);
    sync();
  };
  const quoteB = () => {
    const b = blockOf();
    if (!b) return;
    if (b.tagName === 'BLOCKQUOTE' && !/\b(note|tip|warn)\b/.test(b.className)) {
      const x = document.createElement('p');
      x.textContent = b.textContent.replace(/\u200b/g, '');
      if (!x.textContent) x.innerHTML = '<br>';
      b.replaceWith(x);
      caret(x, true);
      sync();
      return;
    }
    if (!/^(P|DIV|H\d)$/.test(b.tagName)) return;
    const q = document.createElement('blockquote');
    const d = document.createElement('div');
    d.textContent = b.textContent;
    if (!d.textContent) d.innerHTML = '<br>';
    q.appendChild(d);
    b.replaceWith(q);
    caret(d, true);
    sync();
  };
  const dateI = () => {
    const d = new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
    root.current && root.current.focus();
    document.execCommand('insertText', false, d);
    sync();
  };
  const inlMd = () => {
    const s = getSelection();
    if (!s || !s.rangeCount || !s.isCollapsed) return false;
    const n = s.anchorNode;
    if (!n || n.nodeType !== 3 || (n.parentElement && n.parentElement.closest('code,pre'))) return false;
    const o = s.anchorOffset;
    const bf = n.data.slice(0, o);
    const P = [
      [/(^|[^*\w])\*\*([^*\s](?:[^*]*[^*\s])?)\*\*$/, 'b'],
      [/(^|[^*\w])\*([^*\s](?:[^*]*[^*\s])?)\*$/, 'i'],
      [/(^|[^`])`([^`\s](?:[^`]*[^`\s])?)`$/, 'code'],
      [/(^|[^~])~~([^~\s](?:[^~]*[^~\s])?)~~$/, 's'],
      [/(^|[^=])==([^=\s](?:[^=]*[^=\s])?)==$/, 'mark'],
    ];
    for (const [re, tag] of P) {
      const mm = bf.match(re);
      if (!mm) continue;
      const stIdx = o - mm[0].length + mm[1].length;
      const el = document.createElement(tag);
      el.textContent = mm[2];
      const aft = n.data.slice(o);
      n.data = n.data.slice(0, stIdx);
      const z = document.createTextNode('\u200b' + aft);
      n.after(el);
      el.after(z);
      const rg = document.createRange();
      rg.setStart(z, 1);
      rg.collapse(true);
      s.removeAllRanges();
      s.addRange(rg);
      return true;
    }
    return false;
  };

  const buildEmptyCardHtml = () =>
    '<div class="ed-card"><span class="ed-card-dot" contenteditable="false"></span><div class="ed-card-body"><div class="ed-card-t" data-ph="Card title" contenteditable="true"></div><div class="ed-card-d" data-ph="Description…" contenteditable="true"></div></div><button type="button" class="ed-card-rm" contenteditable="false" aria-label="Remove card">×</button></div>';

  const A = {
    p: () => fmtBlock('p'),
    h1: () => fmtBlock('h1'),
    h2: () => fmtBlock('h2'),
    h3: () => fmtBlock('h3'),
    ul: () => list('ul'),
    ol: () => list('ol'),
    ck: () => list('ck'),
    tgl: toggleB,
    quote: quoteB,
    date: dateI,
    note: () => call('note'),
    tip: () => call('tip'),
    warn: () => call('warn'),
    cards: () =>
      put(
        `<div class="ed-cards" data-blk="cards" contenteditable="false"><div class="ed-cards-grid">${buildEmptyCardHtml()}${buildEmptyCardHtml()}</div><button type="button" class="ed-card-add" contenteditable="false">+ Add card</button></div><p><br></p>`,
        '.ed-card-t'
      ),
    qcard: () =>
      put(
        '<div class="ed-qcard" data-blk="qcard" contenteditable="false"><div class="ed-q-head"><div class="ed-q-meta"><div class="ed-q-author" data-ph="Author name" contenteditable="true"></div><div class="ed-q-role" data-ph="Role or team" contenteditable="true"></div></div><span class="ed-q-mark" contenteditable="false">“</span></div><div class="ed-q-body" data-ph="Write quote or highlight…" contenteditable="true"></div></div><p><br></p>',
        '.ed-q-author'
      ),
    qa: () =>
      put(
        '<div class="ed-qa" data-blk="qa" contenteditable="false"><div class="ed-qa-head"><span class="ed-qa-badge" contenteditable="false">Q</span><div class="ed-qa-q" data-ph="Write interview question…" contenteditable="true"></div></div><div class="ed-qa-a" data-ph="Write answer…" contenteditable="true"></div></div><p><br></p>',
        '.ed-qa-q'
      ),
    code: codeB,
    tbl: () => put(EW_TBL, 'th'),
    img: () => fi.current && fi.current.click(),
    hr: () => put('<hr>'),
  };

  const handleCoverUpload = async (file) => {
    if (!file || !/^image\//.test(file.type)) return;
    const u = await shrink(file);
    if (!u) return;
    const id = 'i' + Math.random().toString(36).slice(2, 8);
    loc.current[id] = u;
    p.setImgs && p.setImgs((o) => ({ ...o, [id]: u }));
    commitInlinePatch({ cover: 'img:' + id });
    p.flash && p.flash('Cover image updated');
    db.uploadImage(id, u).then((remoteUrl) => {
      if (remoteUrl && remoteUrl !== u) {
        loc.current[id] = remoteUrl;
        p.setImgs && p.setImgs((o) => ({ ...o, [id]: remoteUrl }));
      }
    });
  };

  const addImgs = async (fs) => {
    for (const f of fs) {
      if (!/^image\//.test(f.type)) continue;
      const u = await shrink(f);
      if (!u) continue;
      const id = 'i' + Math.random().toString(36).slice(2, 8);
      loc.current[id] = u;
      p.setImgs && p.setImgs((o) => ({ ...o, [id]: u }));
      const im = document.createElement('img');
      im.src = u;
      im.setAttribute('data-id', id);
      im.alt = '';
      const fg = document.createElement('figure');
      fg.contentEditable = 'false';
      fg.appendChild(im);
      const c = document.createElement('figcaption');
      c.contentEditable = 'true';
      fg.appendChild(c);
      put(fg.outerHTML, 'figcaption');
      db.uploadImage(id, u).then((remoteUrl) => {
        if (remoteUrl && remoteUrl !== u) {
          loc.current[id] = remoteUrl;
          p.setImgs && p.setImgs((o) => ({ ...o, [id]: remoteUrl }));
          const liveImg = root.current && root.current.querySelector('img[data-id="' + id + '"]');
          if (liveImg) liveImg.setAttribute('src', remoteUrl);
        }
      });
    }
  };

  const impDocx = async (f) => {
    if (!f || ib) return;
    if (!/\.docx$/i.test(f.name)) {
      p.flash && p.flash('A .docx file is required');
      return;
    }
    if (lastBodyRef.current.trim() && !confirm('Replace the current content with the imported document?')) return;
    setIb(true);
    try {
      const imp = await docxImport(f);
      loc.current = { ...loc.current, ...imp.imgs };
      p.setImgs && p.setImgs((o) => ({ ...o, ...imp.imgs }));
      const patch = {};
      if (!titleVal.trim() && imp.title) {
        setTitleVal(imp.title);
        patch.title = imp.title;
      }
      if (!descVal.trim() && imp.desc) {
        setDescVal(imp.desc);
        patch.desc = imp.desc;
      }
      const nextBody = titleVal.trim() && imp.h1 ? '## ' + imp.h1 + '\n\n' + imp.body : imp.body;
      patch.body = nextBody;
      loadDom(nextBody);
      commitInlinePatch(patch);
      p.flash && p.flash('Document imported into page');
      db.uploadImagesMap(imp.imgs).then((uploaded) => {
        if (!uploaded || !Object.keys(uploaded).length) return;
        loc.current = { ...loc.current, ...uploaded };
        p.setImgs && p.setImgs((o) => ({ ...o, ...uploaded }));
        if (root.current) {
          Object.entries(uploaded).forEach(([id, u]) => {
            const liveImg = root.current.querySelector('img[data-id="' + id + '"]');
            if (liveImg && u) liveImg.setAttribute('src', u);
          });
        }
      });
    } catch (e) {
      p.flash && p.flash('Could not read the .docx file');
    }
    setIb(false);
  };

  const flt = sl ? EW_SL.filter((x) => !sl.q || (x[1] + ' ' + x[4]).toLowerCase().includes(sl.q)) : [];
  const wikiMatches = useMemo(() => {
    if (!wiki) return [];
    const qLow = (wiki.q || '').trim().toLowerCase();
    return (res || [])
      .filter((x) => {
        if (!x || x.id === r.id) return false;
        if (!qLow) return true;
        return (
          (x.title || '').toLowerCase().includes(qLow) ||
          (x.disc || '').toLowerCase().includes(qLow) ||
          (x.desc || '').toLowerCase().includes(qLow)
        );
      })
      .sort((a, b) => {
        if (!qLow) return (b.upd || '').localeCompare(a.upd || '');
        const aStarts = (a.title || '').toLowerCase().startsWith(qLow) ? 0 : 1;
        const bStarts = (b.title || '').toLowerCase().startsWith(qLow) ? 0 : 1;
        return aStarts - bStarts || (a.title || '').localeCompare(b.title || '');
      })
      .slice(0, 8);
  }, [wiki, res, r.id]);

  const cTxt = () => {
    const s = getSelection();
    if (!s || !s.rangeCount || !s.isCollapsed) return null;
    let n = s.anchorNode;
    let o = s.anchorOffset;
    if (n && n.nodeType === 1 && o > 0 && n.childNodes[o - 1] && n.childNodes[o - 1].nodeType === 3) {
      n = n.childNodes[o - 1];
      o = n.data.length;
    }
    return n && n.nodeType === 3 ? [n, o] : null;
  };
  const pickCmd = (k) => {
    const plusMode = sl && sl.mode === 'plus';
    const plusTarget = sl && sl.targetEl;
    if (plusMode && plusTarget && plusTarget.isConnected) {
      caret(plusTarget);
    } else {
      const c = cTxt();
      if (c) {
        const [n, o] = c;
        const mm = n.data.slice(0, o).replace(/\u00a0/g, ' ').match(/(^|\s)\/\S*$/);
        if (mm) {
          const stIdx = o - mm[0].length + mm[1].length;
          n.data = n.data.slice(0, stIdx) + n.data.slice(o);
          const rg = document.createRange();
          rg.setStart(n, stIdx);
          rg.collapse(true);
          const s = getSelection();
          s.removeAllRanges();
          s.addRange(rg);
        }
      }
      const b = blockOf();
      if (b && /^(P|H[1-3])$/.test(b.tagName) && !b.textContent.replace(/\u200b/g, '').trim()) {
        b.innerHTML = '<br>';
        caret(b);
      }
    }
    setSl(null);
    A[k] && A[k]();
  };
  const slash = (b) => {
    const c = cTxt();
    if (!b || !c || !/^(P|H[1-3])$/.test(b.tagName)) {
      setSl(null);
      return;
    }
    const [n, o] = c;
    const mm = n.data.slice(0, o).replace(/\u00a0/g, ' ').match(/(?:^|\s)\/(\S*)$/);
    if (!mm) {
      setSl(null);
      return;
    }
    const sr = getSelection().rangeCount ? getSelection().getRangeAt(0).getBoundingClientRect() : null;
    const bb = b.getBoundingClientRect();
    const rawX = (sr && sr.left) || bb.left;
    const rawY = ((sr && sr.bottom) || bb.bottom) + 6;
    const pos = clampMenuPos(rawX, rawY, 254, 340);
    closeMenus('sl');
    setSl({
      x: pos.left,
      y: pos.top,
      q: mm[1].toLowerCase(),
      i: 0,
      mode: 'slash',
    });
  };

  const wikiDetect = (b) => {
    const c = cTxt();
    if (!b || !c || b.tagName === 'PRE') {
      setWiki(null);
      return;
    }
    const [n, o] = c;
    const mm = n.data.slice(0, o).replace(/\u00a0/g, ' ').match(/\[\[([^\]\n]*)$/);
    if (!mm) {
      setWiki(null);
      return;
    }
    const sr = getSelection().rangeCount ? getSelection().getRangeAt(0).getBoundingClientRect() : null;
    const bb = b.getBoundingClientRect();
    const rawX = (sr && sr.left) || bb.left;
    const rawY = ((sr && sr.bottom) || bb.bottom) + 6;
    const pos = clampMenuPos(rawX, rawY, 278, 320);
    closeMenus('wiki');
    setWiki({
      x: pos.left,
      y: pos.top,
      q: mm[1].trim().toLowerCase(),
      i: 0,
    });
  };

  const pickWiki = (doc) => {
    const c = cTxt();
    if (!c || !doc) {
      setWiki(null);
      return;
    }
    const [n, o] = c;
    const before = n.data.slice(0, o);
    const idx = before.lastIndexOf('[[');
    if (idx >= 0) {
      const rg = document.createRange();
      rg.setStart(n, idx);
      rg.setEnd(n, o);
      rg.deleteContents();
      const a = document.createElement('a');
      a.href = `#doc-${doc.id}`;
      a.setAttribute('data-wiki-id', String(doc.id));
      a.className = 'datum-wiki-lk';
      a.textContent = doc.title || 'Standard';
      const sp = document.createTextNode('\u00a0');
      rg.insertNode(sp);
      rg.insertNode(a);
      const nr = document.createRange();
      nr.setStart(sp, 1);
      nr.collapse(true);
      const sel = getSelection();
      if (sel) {
        sel.removeAllRanges();
        sel.addRange(nr);
      }
    }
    setWiki(null);
    sync();
    const curLinks = Array.isArray(r.links) ? r.links : [];
    const alreadyLinked = curLinks.some((l) => linkIdOf(l) === doc.id);
    if (!alreadyLinked && doc.id !== r.id) {
      updateMetaField({ links: [...curLinks, [doc.id, 'soft']] });
    }
  };

  const blkAt = (y) => {
    const rEl = root.current;
    if (!rEl) return null;
    for (const c of rEl.children) {
      const b = c.getBoundingClientRect();
      if (y >= b.top - 6 && y <= b.bottom + 6) return c;
    }
    return null;
  };
  const onMove = (e) => {
    if (!isEditing || sourceMode || drag.current) return;
    const b = blkAt(e.clientY);
    const w = wrap.current;
    if (!b || !w) return;
    const top = b.getBoundingClientRect().top - w.getBoundingClientRect().top + (b.tagName === 'H2' ? 8 : b.tagName === 'H3' ? 4 : 2);
    if (!hd || hd.el !== b || Math.abs(hd.top - top) > 1) setHd({ el: b, top });
  };
  const plus = (e) => {
    if (!hd) return;
    closeMenus('sl');
    const b = hd.el;
    let n = b;
    if (!(b.tagName === 'P' && !b.textContent.trim())) {
      n = document.createElement('p');
      n.innerHTML = '<br>';
      b.after(n);
    }
    caret(n);
    const rect = (e && e.currentTarget && e.currentTarget.getBoundingClientRect()) || n.getBoundingClientRect();
    const pos = clampMenuPos(rect.left + 26, rect.bottom + 6, 254, 360);
    setSl({ x: pos.left, y: pos.top, q: '', i: 0, mode: 'plus', targetEl: n });
    sync(false);
  };
  const grip = (e) => {
    if (!hd) return;
    closeMenus('bm');
    const rect = e.currentTarget.getBoundingClientRect();
    const pos = clampMenuPos(rect.left, rect.bottom + 6, 248, 420);
    const batch = getSelBlocks();
    const targets = batch.length > 1 && batch.includes(hd.el) ? batch : [hd.el];
    setBm({ el: hd.el, targets, x: pos.left, y: pos.top, mode: 'all', curType: blockTypeOf(hd.el) });
  };
  const into = (el) => {
    let target = el;
    if (el.tagName === 'BLOCKQUOTE') target = el.lastElementChild;
    else if (el.tagName === 'UL' || el.tagName === 'OL') target = el.querySelector('li');
    else if (el.tagName === 'PRE') target = el.querySelector('code') || el;
    else if (el.tagName === 'DETAILS') target = el.querySelector('summary') || el;
    caret(target || el);
  };
  const turnSingle = (el, k) => {
    if (!el || !el.isConnected) return;
    into(el);
    const c = el.tagName === 'BLOCKQUOTE' && ['note', 'tip', 'warn'].find((x) => el.classList.contains(x));
    if (el.tagName === 'BLOCKQUOTE' && !c) {
      if (k === 'quote') return;
      quoteB();
      k !== 'p' && A[k] && A[k]();
      return;
    }
    if (c) {
      if (EW_CL[k]) call(k);
      else {
        call(c);
        k !== 'p' && A[k] && A[k]();
      }
      return;
    }
    if (el.tagName === 'PRE') {
      if (k === 'code') return;
      codeB();
      k !== 'p' && A[k] && A[k]();
      return;
    }
    if (el.tagName === 'DETAILS') {
      if (k === 'tgl') return;
      toggleB();
      k !== 'p' && A[k] && A[k]();
      return;
    }
    if (el.tagName === 'UL' || el.tagName === 'OL') {
      if (k === 'p') {
        exec(el.tagName === 'UL' ? 'insertUnorderedList' : 'insertOrderedList');
        return;
      }
      if (k === 'ul' && el.tagName === 'UL') {
        el.querySelectorAll('li').forEach((l) => l.classList.remove('ck'));
        sync();
        return;
      }
    }
    if (k === 'p') fmtBlock('p');
    else A[k] && A[k]();
  };
  const turn = (k) => {
    const targets = (bm && bm.targets && bm.targets.length) ? bm.targets : bm && bm.el ? [bm.el] : [];
    setBm(null);
    targets.forEach((el) => turnSingle(el, k));
    clearSelBlocks();
  };
  const dup = (el) => {
    const batch = getSelBlocks();
    const list = batch.length > 1 ? batch : [el];
    let anchor = list[list.length - 1];
    list.forEach((item) => {
      if (!item || !item.isConnected) return;
      const c = item.cloneNode(true);
      c.classList && c.classList.remove('ewc', 'ewb-sel');
      anchor.after(c);
      anchor = c;
    });
    sync();
  };
  const mv = (el, d) => {
    const target = d < 0 ? el.previousElementSibling : el.nextElementSibling;
    if (!target) return;
    d < 0 ? target.before(el) : target.after(el);
    sync();
  };
  const rm = (el) => {
    const batch = getSelBlocks();
    const list = batch.length > 0 ? batch : el ? [el] : [];
    list.forEach((item) => item && item.isConnected && item.remove());
    if (root.current && !root.current.children.length) root.current.innerHTML = '<p><br></p>';
    clearSelBlocks();
    setFb(null);
    setHd(null);
    const first = root.current && root.current.firstElementChild;
    first && caret(first);
    sync();
  };
  const dStart = (e) => {
    if (!hd) return;
    drag.current = hd.el;
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', ' ');
    e.dataTransfer.setDragImage(hd.el, 0, 0);
  };
  const dOver = (e) => {
    if (!isEditing || sourceMode) return;
    e.preventDefault();
    if (!drag.current) return;
    const target = blkAt(e.clientY);
    if (!target) return;
    const b = target.getBoundingClientRect();
    const after = e.clientY > b.top + b.height / 2;
    setDp({ el: target, after, y: (after ? b.bottom : b.top) - wrap.current.getBoundingClientRect().top });
  };
  const dEnd = () => {
    drag.current = null;
    setDp(null);
  };
  const dDrop = (e) => {
    if (!isEditing || sourceMode) return;
    const d = drag.current;
    if (d) {
      e.preventDefault();
      if (dp && dp.el !== d) {
        dp.after ? dp.el.after(d) : dp.el.before(d);
        sync();
      }
      dEnd();
      return;
    }
    if (e.dataTransfer.files.length) {
      e.preventDefault();
      const fs = [...e.dataTransfer.files];
      const dcFile = fs.find((x) => /\.docx$/i.test(x.name));
      if (dcFile) impDocx(dcFile);
      else addImgs(fs);
    }
  };

  // Marquee / gutter mouse drag block selection (Notion-style lasso across any blocks)
  const onWrapMouseDown = (e) => {
    if (!isEditing || sourceMode || e.button !== 0 || drag.current) return;
    if (e.target.closest && e.target.closest('.ewh,.ew-starter,button,a,input,textarea,figcaption')) return;
    const rEl = root.current;
    if (!rEl) return;
    const rRect = rEl.getBoundingClientRect();
    const inMargin = e.clientX < rRect.left + 2 || e.clientX > rRect.right - 2;
    const onNonText =
      e.target === wrap.current ||
      e.target === rEl ||
      e.target.tagName === 'IMG' ||
      e.target.tagName === 'FIGURE' ||
      e.target.tagName === 'HR';
    if (!inMargin && !onNonText) return;

    const sx = e.clientX;
    const sy = e.clientY;
    let moved = false;

    const onWinMove = (me) => {
      if (!moved && Math.hypot(me.clientX - sx, me.clientY - sy) < 6) return;
      moved = true;
      me.preventDefault();
      const left = Math.min(sx, me.clientX);
      const top = Math.min(sy, me.clientY);
      const width = Math.max(4, Math.abs(me.clientX - sx));
      const height = Math.max(4, Math.abs(me.clientY - sy));
      setLasso({ left, top, width, height });
      const hits = [...rEl.children].filter((ch) => {
        const cr = ch.getBoundingClientRect();
        return cr.bottom >= top && cr.top <= top + height;
      });
      applySelRange(hits);
    };

    const onWinUp = () => {
      window.removeEventListener('mousemove', onWinMove);
      window.removeEventListener('mouseup', onWinUp);
      setLasso(null);
      if (moved) {
        const s = getSelection();
        s && s.removeAllRanges();
        setFigAct(null);
      }
    };

    window.addEventListener('mousemove', onWinMove);
    window.addEventListener('mouseup', onWinUp);
  };

  const onInput = (e) => {
    const ne = e && e.nativeEvent;
    const b = blockOf();
    // Clean accidental leading ## inside H1-H3 headings
    if (b && /^H[1-3]$/.test(b.tagName) && /^#{1,3}\s+/.test(b.textContent)) {
      const rest = b.textContent.replace(/^#{1,3}\s+/, '');
      b.textContent = rest;
      caret(b, true);
      sync();
      return;
    }
    const tx = b && b.tagName === 'P' ? b.textContent.replace(/\u00a0/g, ' ') : '';
    const mm = tx.match(/^(#{1,3}|-|\*|\+|1\.|>|"|\[ ?\]|▸)\s(.*)$/);
    if (mm) {
      const trailing = mm[2] || '';
      if (trailing) b.textContent = trailing;
      else b.innerHTML = '<br>';
      caret(b, Boolean(trailing));
      const mp = { '#': 'h1', '##': 'h2', '###': 'h3', '-': 'ul', '*': 'ul', '+': 'ul', '1.': 'ol', '>': 'quote', '"': 'quote', '▸': 'tgl' };
      const actKey = mp[mm[1]] || 'ck';
      A[actKey] && A[actKey]();
      return;
    }
    if (b && b.tagName === 'P' && (tx === '---' || tx === '___')) {
      b.innerHTML = '<br>';
      caret(b);
      A.hr();
      return;
    }
    if (b && b.tagName === 'P' && tx === '```') {
      b.innerHTML = '<br>';
      caret(b);
      A.code();
      return;
    }
    if (ne && ne.inputType === 'insertText' && /[*`~=]/.test(ne.data || '') && inlMd()) {
      sync();
      return;
    }
    slash(b);
    wikiDetect(b);
    sync();
  };

  const bkp = (e) => {
    const s = getSelection();
    if (!s || !s.rangeCount || !s.isCollapsed) return false;
    const b = blockOf();
    if (!b) return false;
    let el = null;
    if (/^H[1-3]$/.test(b.tagName)) el = b;
    else if (b.tagName === 'BLOCKQUOTE') {
      let c = s.anchorNode;
      while (c && c.parentNode !== b) c = c.parentNode;
      if (c && c.nodeType === 1 && c.tagName === 'DIV') el = c;
    }
    if (!el) return false;
    const r0 = document.createRange();
    r0.selectNodeContents(el);
    r0.setEnd(s.anchorNode, s.anchorOffset);
    if (r0.toString().replace(/\u200b/g, '')) return false;
    e.preventDefault();
    if (el === b) fmtBlock('p');
    else {
      const x = document.createElement('p');
      x.innerHTML = el.innerHTML || '<br>';
      if (b.querySelectorAll(':scope>div').length > 1) {
        el.remove();
        b.before(x);
      } else b.replaceWith(x);
      caret(x);
    }
    sync();
    return true;
  };

  const onKey = (e) => {
    const mod = e.metaKey || e.ctrlKey;
    const selBlks = getSelBlocks();
    if (selBlks.length) {
      if (e.key === 'Backspace' || e.key === 'Delete') {
        e.preventDefault();
        rm();
        return;
      }
      if (mod && !e.shiftKey && e.key.toLowerCase() === 'd') {
        e.preventDefault();
        dup(selBlks[0]);
        clearSelBlocks();
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        clearSelBlocks();
        setFb(null);
        return;
      }
    }
    if (mod && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'a' && root.current && !up('[data-blk]')) {
      const b = blockOf();
      const s = getSelection();
      const curSelected = s && !s.isCollapsed ? s.toString().replace(/\u200b/g, '').trim() : '';
      const blkText = b ? b.textContent.replace(/\u200b/g, '').trim() : '';
      if (!blkText || curSelected === blkText) {
        e.preventDefault();
        applySelRange([...root.current.children]);
        return;
      }
    }
    if (e.key === 'Enter' && !e.shiftKey) {
      const edHeader = up('.ed-card-t, .ed-q-author, .ed-q-role, .ed-qa-q');
      if (edHeader) {
        e.preventDefault();
        const host = edHeader.closest('.ed-card, .ed-qcard, .ed-qa');
        if (edHeader.classList.contains('ed-card-t')) caret(host && host.querySelector('.ed-card-d'));
        else if (edHeader.classList.contains('ed-q-author')) caret(host && host.querySelector('.ed-q-role'));
        else if (edHeader.classList.contains('ed-q-role')) caret(host && host.querySelector('.ed-q-body'));
        else if (edHeader.classList.contains('ed-qa-q')) caret(host && host.querySelector('.ed-qa-a'));
        return;
      }
    }
    if (e.key === 'Backspace' && !sl && bkp(e)) return;
    if (mod && e.altKey && /^Digit[0-3]$/.test(e.code)) {
      e.preventDefault();
      A[['p', 'h1', 'h2', 'h3'][+e.code.slice(5)]]();
      return;
    }
    if (mod && e.shiftKey && !e.altKey && /^Digit[789]$/.test(e.code)) {
      e.preventDefault();
      A[{ Digit7: 'ol', Digit8: 'ul', Digit9: 'ck' }[e.code]]();
      return;
    }
    if (mod && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'e') {
      e.preventDefault();
      wrapSelectionTag('code');
      return;
    }
    if (mod && e.shiftKey && !e.altKey && e.key.toLowerCase() === 'h') {
      e.preventDefault();
      wrapSelectionTag('mark');
      return;
    }
    if (mod && e.shiftKey && !e.altKey && e.key.toLowerCase() === 's') {
      e.preventDefault();
      exec('strikeThrough');
      return;
    }
    if (wiki) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        if (wikiMatches.length) {
          e.preventDefault();
          setWiki({ ...wiki, i: (wiki.i + (e.key === 'ArrowDown' ? 1 : -1) + wikiMatches.length) % wikiMatches.length });
        }
        return;
      }
      if ((e.key === 'Enter' || e.key === 'Tab') && wikiMatches.length) {
        e.preventDefault();
        pickWiki(wikiMatches[wiki.i] || wikiMatches[0]);
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        e.stopPropagation();
        setWiki(null);
        return;
      }
    }
    if (sl && flt.length) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        setSl({ ...sl, i: (sl.i + (e.key === 'ArrowDown' ? 1 : -1) + flt.length) % flt.length });
        return;
      }
      if (e.key === 'Enter') {
        e.preventDefault();
        pickCmd(flt[sl.i][0]);
        return;
      }
    }
    if (sl && e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      setSl(null);
      return;
    }
    if (e.key === 'Tab') {
      const c = up('td,th');
      if (c) {
        e.preventDefault();
        const n = c.nextElementSibling || (c.parentNode.nextElementSibling && c.parentNode.nextElementSibling.cells[0]);
        caret(n || addRow(c).cells[0]);
      }
    }
    if (e.key === 'Enter' && !e.shiftKey && !sl) {
      const b = blockOf();
      if (b && /^H[1-3]$/.test(b.tagName)) {
        const s = getSelection();
        if (s && s.rangeCount && s.isCollapsed) {
          const aft = document.createRange();
          aft.selectNodeContents(b);
          aft.setStart(s.anchorNode, s.anchorOffset);
          if (!aft.toString().replace(/\u200b/g, '').trim()) {
            e.preventDefault();
            const x = document.createElement('p');
            x.innerHTML = '<br>';
            b.after(x);
            caret(x);
            sync();
            return;
          }
        }
      }
      const q = up('blockquote');
      if (q) {
        let c = getSelection().anchorNode;
        while (c && c.parentNode !== q) c = c.parentNode;
        if (c && c.nodeType === 1 && c.tagName === 'DIV' && !c.textContent.trim()) {
          e.preventDefault();
          c.remove();
          const x = document.createElement('p');
          x.innerHTML = '<br>';
          q.after(x);
          caret(x);
          sync();
        }
      }
    }
    if (mod && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      e.stopPropagation();
      link();
    }
    if (mod && e.shiftKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) {
      e.preventDefault();
      const b = blockOf();
      if (b) {
        mv(b, e.key === 'ArrowUp' ? -1 : 1);
        caret(b, true);
      }
    }
    if (mod && !e.shiftKey && e.key.toLowerCase() === 'd') {
      e.preventDefault();
      const b = blockOf();
      b && dup(b);
    }
  };

  const onCanvasClick = (e) => {
    const tEl = e.target;
    const addBtn = tEl.closest && tEl.closest('.ed-card-add');
    if (addBtn) {
      e.preventDefault();
      const cardsBlk = addBtn.closest('.ed-cards');
      const grid = cardsBlk && cardsBlk.querySelector('.ed-cards-grid');
      if (grid) {
        const tp = document.createElement('template');
        tp.innerHTML = buildEmptyCardHtml();
        const card = tp.content.firstElementChild;
        grid.appendChild(card);
        sync();
        caret(card.querySelector('.ed-card-t'));
      }
      return;
    }
    const rmBtn = tEl.closest && tEl.closest('.ed-card-rm');
    if (rmBtn) {
      e.preventDefault();
      const card = rmBtn.closest('.ed-card');
      const cardsBlk = rmBtn.closest('.ed-cards');
      const grid = cardsBlk && cardsBlk.querySelector('.ed-cards-grid');
      if (grid && card) {
        if (grid.querySelectorAll('.ed-card').length > 1) {
          card.remove();
          sync();
        } else if (cardsBlk) {
          rm(cardsBlk);
        }
      }
      return;
    }
    const wikiEl = tEl.closest && tEl.closest('a.datum-wiki-lk');
    if (wikiEl) {
      e.preventDefault();
      if ((e.metaKey || e.ctrlKey) && wikiEl.dataset.wikiId) {
        p.go && p.go(Number(wikiEl.dataset.wikiId));
      }
      return;
    }
    if (tEl === root.current) {
      const last = root.current.lastElementChild;
      if (last && last.tagName === 'P' && !last.textContent.trim()) caret(last);
      else {
        const n = document.createElement('p');
        n.innerHTML = '<br>';
        root.current.appendChild(n);
        caret(n);
      }
      return;
    }
    const li = tEl.closest && tEl.closest('li.ck');
    if (li && e.clientX - li.getBoundingClientRect().left < 28) {
      e.preventDefault();
      li.classList.toggle('on');
      sync();
      return;
    }
    if (tEl.tagName === 'IMG') {
      if (e.detail === 2 || !isEditing) {
        setFigAct(null);
        setZm(tEl.src);
      } else {
        const fig = tEl.closest('figure');
        if (fig) {
          closeMenus('figAct');
          const rF = fig.getBoundingClientRect();
          setFigAct({
            fig,
            src: tEl.src,
            w: fig.getAttribute('data-w') || '100',
            x: Math.min(Math.max(rF.left + rF.width / 2, 140), innerWidth - 140),
            y: Math.max(rF.top + 10, 64),
          });
        }
      }
    }
  };

  // Reading progress tracking
  useEffect(() => {
    const bucket = Math.round(pg * 10);
    const sig = `${r.id}:${bucket}`;
    if (lastRecBucketRef.current.key === sig) return;
    lastRecBucketRef.current.key = sig;
    p.rec && p.rec(r.id, pg);
  }, [r.id, Math.round(pg * 10)]);

  const reviewDays = (cat && cat.reviewDays) || 90;
  const ageDays = isNews ? 0 : days(r.verified || r.upd);
  const isStale = !isNews && ageDays > reviewDays;
  const min = Math.max(1, Math.round(plain(r.body || '').split(' ').length / 170));

  const breadcrumb =
    cat && cat.vis === 'Restricted' && !can.viewCat(cat, p.role, userName)
      ? 'Restricted Space'
      : cat
      ? cat.path.join(' › ')
      : 'Datum';

  const hasImpact = useMemo(() => {
    if (
      (r.links || []).some((l) => {
        const toId = linkIdOf(l);
        return toId !== r.id && res.some((x) => x.id === toId);
      })
    )
      return true;
    if (isNews) return false;
    return res.some(
      (x) =>
        x.id !== r.id &&
        ((x.links || []).some((l) => linkIdOf(l) === r.id) ||
          x.node === r.node ||
          (x.tags || []).some((t) => (r.tags || []).includes(t)))
    );
  }, [isNews, r, res]);

  const activeHeadingList = isEditing && !sourceMode ? liveToc : m.toc;
  const tocItems = useMemo(
    () => (hasImpact ? [...activeHeadingList, { id: 'impact-graph', t: 'Dependency & Impact Map', l: 2 }] : activeHeadingList),
    [activeHeadingList, hasImpact]
  );

  // Deterministic scroll-spy & top reading bar (rAF-throttled)
  useEffect(() => {
    const updateScroll = () => {
      scrollRafRef.current = 0;
      const d = document.documentElement;
      const maxScroll = d.scrollHeight - d.clientHeight;
      const nextPg = maxScroll > 20 ? Math.min(1, Math.max(0, d.scrollTop / maxScroll)) : 1;
      if (Math.round(nextPg * 100) !== Math.round(pgRef.current * 100)) {
        pgRef.current = nextPg;
        setPg(nextPg);
      }

      if (!tocItems.length) {
        if (actRef.current !== '') {
          actRef.current = '';
          setAct('');
        }
        return;
      }
      if (Date.now() < clickLockRef.current) return;

      if (maxScroll > 20 && d.scrollTop + d.clientHeight >= d.scrollHeight - 24) {
        const lastId = tocItems[tocItems.length - 1].id;
        if (actRef.current !== lastId) {
          actRef.current = lastId;
          setAct(lastId);
        }
        return;
      }

      let currentId = tocItems[0].id;
      for (const t of tocItems) {
        const el = document.getElementById(t.id);
        if (!el) continue;
        if (el.getBoundingClientRect().top <= 145) currentId = t.id;
        else break;
      }
      if (actRef.current !== currentId) {
        actRef.current = currentId;
        setAct(currentId);
      }
    };

    const scheduleScroll = () => {
      if (scrollRafRef.current) return;
      scrollRafRef.current = requestAnimationFrame(updateScroll);
    };

    scheduleScroll();
    window.addEventListener('scroll', scheduleScroll, { passive: true });
    window.addEventListener('resize', scheduleScroll, { passive: true });
    const k = (e) => {
      if (e.key === 'Escape') {
        if (document.querySelector('.insp-dr, .qc-ov, .asel-menu, .pdl-pub, .side.open')) return;
        if (fbPop) setFbPop(null);
        else if (figAct) setFigAct(null);
        else if (sl) setSl(null);
        else if (bm) setBm(null);
        else if (lk) setLk(null);
        else if (zm) setZm(null);
        else if (selCount) {
          clearSelBlocks();
          setFb(null);
        } else if (!document.activeElement || !wrap.current || !wrap.current.contains(document.activeElement)) {
          p.back && p.back();
        }
      }
    };
    document.addEventListener('keydown', k);
    return () => {
      if (scrollRafRef.current) {
        cancelAnimationFrame(scrollRafRef.current);
        scrollRafRef.current = 0;
      }
      window.removeEventListener('scroll', scheduleScroll);
      window.removeEventListener('resize', scheduleScroll);
      document.removeEventListener('keydown', k);
    };
  }, [r.id, zm, sl, bm, lk, fbPop, figAct, selCount, tocItems]);

  const goToId = (id) => {
    const e = document.getElementById(id);
    if (!e) return;
    clickLockRef.current = Date.now() + 650;
    setAct(id);
    e.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const sendReaderChat = async (question) => {
    const q = String(question || '').trim();
    if (!q || !p.onSendChat) return;
    setReaderChatInput('');
    await p.onSendChat({
      query: q,
      scopeDocId: readerChatScope === 'doc' ? r.id : null,
      scopeDocTitle: readerChatScope === 'doc' ? r.title : '',
      scope: readerChatScope,
    });
  };

  const handleReaderSource = (s) => {
    if (!s || !s.id) return;
    if (
      String(s.id).startsWith('task:') ||
      String(s.id).startsWith('note:') ||
      String(s.id).startsWith('res:')
    ) {
      p.onOpenBrainSource && p.onOpenBrainSource(s);
      return;
    }
    if (String(s.id) === String(r.id)) {
      if (s.sectionId) {
        goToId(s.sectionId);
        const el = document.getElementById(s.sectionId);
        if (el) {
          el.classList.remove('rd-sec-flash');
          void el.offsetWidth;
          el.classList.add('rd-sec-flash');
          setTimeout(() => el.classList.remove('rd-sec-flash'), 2200);
        }
      }
      return;
    }
    p.go && p.go(s.id, s.sectionId ? { sectionId: s.sectionId } : undefined);
  };

  const updateMetaField = (patch) => {
    commitInlinePatch(patch);
  };

  const tplMap = isNews ? NEWS_TPL : TPL;

  const applyTemplate = (tplKey) => {
    if (!tplKey || tplMap[tplKey] === undefined) return;
    if (lastBodyRef.current.trim() && !confirm(`Replace current body with the “${tplKey}” template?`)) return;
    const tplBody = tplMap[tplKey];
    loadDom(tplBody);
    commitInlinePatch({ body: tplBody });
    p.flash && p.flash(`Applied “${tplKey}” template`);
  };

  const commitNewTag = () => {
    const clean = newTag.trim().replace(/^#+/, '');
    if (clean && !(r.tags || []).includes(clean)) {
      updateMetaField({ tags: [...(r.tags || []), clean] });
    }
    setNewTag('');
    setAddingTag(false);
  };

  if (p.bridgeRef) {
    p.bridgeRef.current = {
      docId: r.id,
      sourceMode,
      ib,
      applyTemplate,
      triggerDocx: () => dx.current && dx.current.click(),
      toggleSourceMode: () => {
        if (!sourceMode && root.current) {
          setSourceText(ewMd(root.current, { ...imgs, ...loc.current }));
        } else if (sourceMode) {
          commitInlinePatch({ body: sourceText });
        }
        setSourceMode((v) => !v);
      },
      saveSnapshot: () => {
        const curBody = sourceMode ? sourceText : root.current ? ewMd(root.current, { ...imgs, ...loc.current }) : r.body;
        p.onSaveSnapshot && p.onSaveSnapshot(r.id, curBody);
      },
    };
  }

  const Bt = (l, fn, tt, on, cls) =>
    html`<button
      key=${(typeof l === 'string' ? l : '') + (tt || '')}
      type="button"
      className=${[on ? 'on' : '', cls || ''].filter(Boolean).join(' ')}
      title=${tt || (typeof l === 'string' ? l : '')}
      onMouseDown=${(e) => e.preventDefault()}
      onClick=${fn}
    >
      ${l}
    </button>`;
  const V = (k) => html`<i key=${k} className="ewv"></i>`;
  const pct = Math.round(pg * 100);

  const curSec = useMemo(
    () => (act ? tocItems.find((x) => x.id === act) || null : null),
    [tocItems, act]
  );

  const TL = (t) =>
    html`<div key=${t.id} className="toc-row">
      <a
        href=${'#' + t.id}
        className=${(t.l === 3 ? 'l3 ' : '') + (act === t.id ? 'on' : '')}
        onClick=${(e) => {
          e.preventDefault();
          goToId(t.id);
        }}
      >
        ${t.t}
      </a>
      ${!isGuest &&
      p.onAddNoteForDoc &&
      html`<button
        type="button"
        className="toc-clip"
        title=${`Clip § ${t.t} to Private Note`}
        aria-label=${`Clip ${t.t} to Private Note`}
        onClick=${(e) => {
          e.stopPropagation();
          p.onAddNoteForDoc(r, { id: t.id, title: t.t });
        }}
      >
        <${Ic} n="plus" s=${12} />
      </button>`}
    </div>`;

  const dupMatch = useMemo(() => {
    if (isNews || !canEditItem || titleVal.trim().length <= 5) return null;
    return (res || []).find(
      (x) =>
        x.id !== r.id &&
        ((urlVal.trim() && x.url && x.url.trim().toLowerCase() === urlVal.trim().toLowerCase()) ||
          x.title.trim().toLowerCase() === titleVal.trim().toLowerCase())
    );
  }, [isNews, res, r.id, titleVal, urlVal, canEditItem]);

  const backlinks = useMemo(() => {
    const idStr = String(r.id);
    const wikiNeedle = `|${idStr}]]`;
    const wikiTitleNeedle = r.title ? `[[${r.title.trim().toLowerCase()}]]` : '';
    const docs = (res || [])
      .filter((x) => {
        if (!x || x.id === r.id) return false;
        if ((x.body || '').includes(wikiNeedle)) return true;
        return (x.links || []).some((l) => (typeof l === 'object' ? l.to === r.id : l === r.id));
      })
      .map((x) => ({
        kind: 'doc',
        id: x.id,
        title: x.title || 'Untitled',
        sub: x.disc || 'Standard',
        color: DC[x.disc] || '#0a84ff',
      }));
    const noteMentions = (p.privNotes || [])
      .filter((n) => {
        const linked = Array.isArray(n.linkedItemIds) && n.linkedItemIds.includes(r.id);
        const bodyLow = (n.body || '').toLowerCase();
        const inBody =
          (n.body || '').includes(wikiNeedle) ||
          (wikiTitleNeedle && bodyLow.includes(wikiTitleNeedle));
        return linked || inBody;
      })
      .map((n) => ({
        kind: 'note',
        id: n.id,
        title: n.title || 'Private Note',
        sub: n.project ? `Note · ${n.project}` : 'Private Note',
        color: '#bf5af2',
      }));
    const resourceMentions = (p.privResources || [])
      .filter(
        (pr) =>
          Number(pr.linkedItemId) === Number(r.id) ||
          (Array.isArray(pr.linkedItemIds) && pr.linkedItemIds.includes(r.id))
      )
      .map((pr) => ({
        kind: 'resource',
        id: pr.id,
        title: pr.title || 'Personal Resource',
        sub: pr.project ? `Resource · ${pr.project}` : 'Resource',
        color: '#30d158',
      }));
    return [...docs, ...noteMentions, ...resourceMentions];
  }, [res, r.id, r.title, p.privNotes, p.privResources]);

  const usersByName = useMemo(() => new Map((p.users || []).map((u) => [u.name, u])), [p.users]);
  const newsCatObj = isNews
    ? NEWS_CATEGORIES.find((c) => c.id === (r.feedCategory || 'technical')) || NEWS_CATEGORIES[1]
    : null;
  const resolvedCover = resolveMediaUrl(r.cover, { ...imgs, ...loc.current });
  const portalRoot = typeof document !== 'undefined' ? document.body : null;
  const tplKeys = Object.keys(tplMap).filter((tk) => tk !== 'Blank article' && tk !== 'Blank story');

  return html`<article className="rd">
    ${portalRoot &&
    createPortal(
      html`<div className="rd-prog-track" aria-hidden="true">
        <div className="rd-prog-fill" style=${{ width: pct + '%' }}></div>
      </div>`,
      portalRoot
    )}

    <header className="rdh">
      <div className="rd-topbar">
        <div className="rd-topbar-l">
          <button type="button" className="rd-back" onClick=${p.back}>
            <${Ic} n="chev" s=${14} /><span>Back</span>
          </button>
          <span className="rd-crumb" title=${isNews ? `Newsfeed · ${(newsCatObj && newsCatObj.label) || 'Post'}` : breadcrumb}>
            <span
              className="rd-crumb-dot"
              style=${{ background: isNews ? (newsCatObj && newsCatObj.color) || '#0a84ff' : DC[r.disc] || 'var(--blue)' }}
            ></span>
            <b>${isNews ? 'Newsfeed' : breadcrumb}</b>
            <span className="rd-crumb-sep">·</span>
            <span>
              ${isNews
                ? `${(newsCatObj && newsCatObj.label) || 'Tech & Tools'}${r.feedKind === 'update' ? ' · Quick Update' : ''}`
                : TY[r.type] || 'Document'}
            </span>
          </span>
        </div>

        <div className="rd-topbar-r">
          ${syncState === 'Saving…' &&
          html`<div className="collab-bar">
            <span className="collab-status">
              <span className="collab-dot live"></span>
              <span>${syncState}</span>
            </span>
          </div>`}

          ${canEditItem &&
          html`<div className="rd-mode-pill" role="group" aria-label="Page mode">
            <button type="button" className=${!readLock ? 'on' : ''} onClick=${() => setReadLock(false)}>Edit</button>
            <button type="button" className=${readLock ? 'on' : ''} onClick=${() => {
              closeMenus();
              setFb(null);
              clearSelBlocks();
              setReadLock(true);
            }}>Read</button>
          </div>`}

          ${!canEditItem &&
          (safeUrl(r.url, { allowMailto: false })
            ? html`<a className="btn sm p" href=${safeUrl(r.url, { allowMailto: false })} target="_blank" rel="noopener noreferrer">
                <${Ic} n="openx" s=${13} /> Open
              </a>`
            : html`<button
                type="button"
                className=${'btn sm rd-ai-btn' + (readerChatOpen ? ' on' : '')}
                onClick=${() => setReaderChatOpen((v) => !v)}
                title="Ask Datum AI about this page"
                aria-expanded=${readerChatOpen}
              >
                <${Ic} n="spark" s=${13} />
                <span>Ask AI</span>
              </button>`)}

          ${canEditItem &&
          canPublishCat &&
          (r.status === 'Draft' || r.status === 'Review') &&
          html`<button
            type="button"
            className="btn sm p"
            disabled=${!titleVal.trim()}
            onClick=${() => updateMetaField({ status: 'Approved' })}
          >
            Publish
          </button>`}

          ${canEditItem &&
          !canPublishCat &&
          r.status === 'Draft' &&
          html`<button
            type="button"
            className="btn sm p"
            disabled=${!titleVal.trim() || (!isNews && descVal.trim().length < 5)}
            onClick=${() => updateMetaField({ status: 'Review' })}
          >
            Submit
          </button>`}

          <${ActionMenuButton}
            ariaLabel="Page actions"
            title="Tools, Cover, Inspector & Actions"
            active=${Boolean(readerChatOpen || p.fav)}
            sections=${[
              {
                title: 'Tools',
                items: [
                  (canEditItem || r.url) && {
                    key: 'ask-ai',
                    label: 'Ask AI',
                    icon: 'spark',
                    checked: readerChatOpen,
                    onClick: () => setReaderChatOpen((v) => !v),
                  },
                  !isGuest &&
                    p.onAddNoteForDoc && {
                      key: 'add-note',
                      label: 'Add to Notes',
                      icon: 'note',
                      onClick: () => p.onAddNoteForDoc(r, curSec ? { id: curSec.id, title: curSec.t } : null),
                    },
                  !isGuest &&
                    p.onAddTaskForDoc && {
                      key: 'create-task',
                      label: 'Create Task',
                      icon: 'check',
                      onClick: () => p.onAddTaskForDoc(r, curSec ? { id: curSec.id, title: curSec.t } : null),
                    },
                  canEditItem &&
                    safeUrl(r.url, { allowMailto: false }) && {
                      key: 'open-url',
                      label: 'Open External Link',
                      icon: 'openx',
                      onClick: () =>
                        window.open(safeUrl(r.url, { allowMailto: false }), '_blank', 'noopener,noreferrer'),
                    },
                ],
              },
              {
                title: isNews ? 'Post' : 'Document',
                items: [
                  !isGuest &&
                    p.tf && {
                      key: 'bookmark',
                      label: p.fav ? 'Remove Bookmark' : 'Bookmark',
                      icon: 'star',
                      checked: p.fav,
                      onClick: () => p.tf(r.id),
                    },
                  !isGuest &&
                    p.info && {
                      key: 'inspector',
                      label: 'Inspector & Properties…',
                      icon: 'sliders',
                      onClick: () => p.info(r.id),
                    },
                  isEditing && {
                    key: 'cover-upload',
                    label: resolvedCover ? 'Change Cover Image…' : 'Add Cover Image…',
                    icon: 'media',
                    onClick: () => covRef.current && covRef.current.click(),
                  },
                  isEditing && {
                    key: 'cover-url',
                    label: 'Set Cover URL…',
                    icon: 'link',
                    onClick: () => {
                      setCoverDraft(r.cover && !String(r.cover).startsWith('img:') ? r.cover : '');
                      setCoverUrlBar((v) => !v);
                    },
                  },
                  isEditing &&
                    resolvedCover && {
                      key: 'cover-remove',
                      label: 'Remove Cover',
                      icon: 'x',
                      onClick: () => commitInlinePatch({ cover: '' }),
                    },
                ],
              },
              canEditItem &&
                p.onDelete && {
                  items: [
                    {
                      key: 'delete-item',
                      label: isNews ? 'Delete Post' : 'Delete Document',
                      confirmLabel: 'Confirm Delete',
                      icon: 'trash',
                      danger: true,
                      onClick: () => p.onDelete(r.id),
                    },
                  ],
                },
            ].filter(Boolean)}
          />
        </div>
      </div>

      ${(resolvedCover || isEditing) &&
      html`<div className="rd-cover-wrap">
        ${resolvedCover
          ? html`<div className="rd-cover-frame">
              <img src=${resolvedCover} alt=${titleVal || 'Cover'} />
              ${isEditing &&
              html`<div className="rd-cover-acts">
                <button type="button" onClick=${() => covRef.current && covRef.current.click()}>Change</button>
                <button type="button" className="dng" onClick=${() => commitInlinePatch({ cover: '' })}>Remove</button>
              </div>`}
            </div>`
          : isEditing &&
            html`<div className="rd-cover-empty">
              <button type="button" className="rd-cover-chip" onClick=${() => covRef.current && covRef.current.click()}>
                <${Ic} n="media" s=${13} />
                <span>Add cover</span>
              </button>
            </div>`}

        ${coverUrlBar &&
        isEditing &&
        html`<div className="rd-cover-url-bar">
          <input
            type="url"
            placeholder="https://… cover image URL"
            value=${coverDraft}
            onChange=${(e) => setCoverDraft(e.target.value)}
            onKeyDown=${(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                const u = coverDraft.trim();
                if (u) {
                  commitInlinePatch({ cover: u });
                  setCoverUrlBar(false);
                }
              } else if (e.key === 'Escape') {
                setCoverUrlBar(false);
              }
            }}
          />
          <button
            type="button"
            className="btn sm p"
            onClick=${() => {
              const u = coverDraft.trim();
              if (u) {
                commitInlinePatch({ cover: u });
                setCoverUrlBar(false);
              }
            }}
          >
            Apply
          </button>
          <button type="button" className="btn sm" onClick=${() => setCoverUrlBar(false)}>Cancel</button>
        </div>`}
      </div>`}

      ${isEditing
        ? html`<div className="rd-title-wrap">
            <h1>
              <textarea
                className="rd-title-input"
                rows="1"
                placeholder=${isNews ? 'Untitled post…' : 'Untitled standard…'}
                value=${titleVal}
                ref=${(el) => {
                  titleRef.current = el;
                  if (el) {
                    el.style.height = 'auto';
                    el.style.height = el.scrollHeight + 'px';
                  }
                }}
                onFocus=${() => {
                  activeFieldRef.current = 'title';
                }}
                onBlur=${() => {
                  activeFieldRef.current = null;
                  flushPendingReaderSaves();
                }}
                onChange=${(e) => {
                  const val = e.target.value.replace(/\r?\n/g, '');
                  setTitleVal(val);
                  scheduleInlineMetaPatch({ title: val });
                }}
                onKeyDown=${(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    root.current && caret(root.current.firstElementChild || root.current);
                  }
                }}
              />
            </h1>
          </div>`
        : html`<h1>${r.title || (isNews ? 'Untitled post' : 'Untitled standard')}</h1>`}

      ${isEditing
        ? html`<div className="rd-desc-wrap">
            <p className="lead">
              <textarea
                className="rd-desc-input"
                rows="1"
                placeholder=${isNews ? 'Short summary for the Newsfeed card…' : 'Add a concise summary…'}
                value=${descVal}
                ref=${(el) => {
                  if (el) {
                    el.style.height = 'auto';
                    el.style.height = el.scrollHeight + 'px';
                  }
                }}
                onFocus=${() => {
                  activeFieldRef.current = 'desc';
                }}
                onBlur=${() => {
                  activeFieldRef.current = null;
                  flushPendingReaderSaves();
                }}
                onChange=${(e) => {
                  const val = e.target.value;
                  setDescVal(val);
                  scheduleInlineMetaPatch({ desc: val });
                }}
                onKeyDown=${(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    root.current && caret(root.current.firstElementChild || root.current);
                  }
                }}
              />
            </p>
          </div>`
        : descVal && html`<p className="lead">${descVal}</p>`}

      ${dupMatch &&
      html`<div className="box" style=${{ marginTop: 10 }}>
        <b>Possible Duplicate Detected</b> Matches existing item: “${dupMatch.title}” (${dupMatch.url || dupMatch.author}).
      </div>`}

      <div className="row rd-meta">
        <${Pill} s=${r.status} />
        ${r.vis && r.vis !== 'Internal' && html`<${VisPill} v=${r.vis} />`}
        <button
          type="button"
          className="rd-meta-props"
          onClick=${() => p.info && p.info(r.id)}
          title="Open Inspector to change Type or properties"
        >
          ${TY[r.type] || 'Document'}${isNews && newsCatObj ? ` · ${newsCatObj.label}` : ''}
        </button>
        <span className="rd-meta-disc"><i className="dd" style=${{ background: DC[r.disc] }}></i> ${r.disc || 'VDC'}</span>
        <span>·</span>
        <span>${r.author}</span>
        <span>·</span>
        <span>Updated ${fmt(r.upd)}</span>
        ${isNews && html`<${Fragment}><span>·</span><span>${r.readTime || estimateReadTime(initialBodyText)} read</span></${Fragment}>`}
        ${isStale && html`<${Fragment}><span>·</span><span className="stale">Review (${ageDays}d)</span></${Fragment}>`}
        ${p.req && p.req.includes(r.id) && html`<span className="pill" style=${{ '--c': '#ff3b30' }}>Required</span>`}
      </div>

      ${!isNews &&
      r.status === 'Archived' &&
      html`<div className="box" style=${{ marginTop: 14 }}>
        <b>Archived Content</b>This item is archived and kept only for historical reference.
      </div>`}
    </header>

    <div className=${'rdl' + (readerChatOpen ? ' has-ai' : tocItems.length > 1 ? '' : ' one')}>
      <div className="rd-main">
        ${tocItems.length > 1 && html`<details className="mtoc"><summary>Contents</summary>${tocItems.map(TL)}</details>`}

        ${isEditing
          ? html`<div
              className="ewbw notion-wrap"
              ref=${wrap}
              onMouseDown=${onWrapMouseDown}
              onMouseMove=${onMove}
              onMouseEnter=${() => clearTimeout(lt.current)}
              onMouseLeave=${() => {
                lt.current = setTimeout(() => setHd(null), 260);
              }}
              onDragOver=${dOver}
              onDrop=${dDrop}
              onDragEnd=${dEnd}
            >
              ${sourceMode
                ? html`<textarea
                    key="src"
                    className="ewsrc"
                    value=${sourceText}
                    onChange=${(e) => {
                      const v = e.target.value;
                      setSourceText(v);
                      scheduleAutoSave(v);
                    }}
                    spellCheck="false"
                  />`
                : html`<${Fragment}>
                    <div
                      ref=${root}
                      className="prose ewb notion-canvas"
                      contentEditable="true"
                      suppressContentEditableWarning=${true}
                      spellCheck="true"
                      role="textbox"
                      aria-multiline="true"
                      aria-label="Document body"
                      onInput=${onInput}
                      onKeyDown=${onKey}
                      onClick=${onCanvasClick}
                      onPaste=${(e) => {
                        const fs = [...e.clipboardData.files];
                        e.preventDefault();
                        if (fs.length) {
                          addImgs(fs);
                          return;
                        }
                        const tx = e.clipboardData.getData('text/plain');
                        if (!tx) return;
                        const selObj = getSelection();
                        const anchorEl =
                          selObj && selObj.anchorNode
                            ? selObj.anchorNode.nodeType === 3
                              ? selObj.anchorNode.parentElement
                              : selObj.anchorNode
                            : null;
                        if (anchorEl && anchorEl.closest && anchorEl.closest('pre')) {
                          document.execCommand('insertText', false, tx);
                          return;
                        }
                        const rawTrim = tx.trim();
                        const u = safeUrl(rawTrim, { allowMailto: false, allowUtk: true });
                        if (u && /^https?:\/\/\S+\.(?:png|jpe?g|webp|gif)(?:\?\S*)?$/i.test(u)) {
                          put(
                            '<figure contenteditable="false"><img src="' +
                              esc(u) +
                              '" alt="" loading="lazy" decoding="async"><figcaption contenteditable="true"></figcaption></figure><p><br></p>',
                            'figcaption'
                          );
                          return;
                        }
                        if (u && /^(?:https?:\/\/|utk:\/\/open\?)/i.test(u)) {
                          const s = getSelection();
                          if (s.rangeCount && !s.isCollapsed) document.execCommand('createLink', false, u);
                          else document.execCommand('insertHTML', false, '<a href="' + esc(u) + '">' + esc(u) + '</a>');
                          sync();
                          return;
                        }
                        if (/\n/.test(rawTrim) && /^(#{1,3} |[-*] |\d+\. |> |```|\|)/m.test(rawTrim)) {
                          put(sanitizeHtml(toDom(rawTrim).innerHTML));
                          return;
                        }
                        document.execCommand('insertText', false, tx);
                      }}
                    ></div>

                    ${hd &&
                    html`<div className="ewh" style=${{ top: hd.top }}>
                      <button type="button" title="Add block below" onClick=${plus}>+</button>
                      <button
                        type="button"
                        title="Drag to move · click for menu"
                        draggable="true"
                        onDragStart=${dStart}
                        onDragEnd=${dEnd}
                        onClick=${grip}
                      >
                        <svg width="10" height="14" viewBox="0 0 10 14" fill="currentColor">
                          <circle cx="2.5" cy="2.5" r="1.2" />
                          <circle cx="7.5" cy="2.5" r="1.2" />
                          <circle cx="2.5" cy="7" r="1.2" />
                          <circle cx="7.5" cy="7" r="1.2" />
                          <circle cx="2.5" cy="11.5" r="1.2" />
                          <circle cx="7.5" cy="11.5" r="1.2" />
                        </svg>
                      </button>
                    </div>`}
                    ${dp && html`<div className="ewdp" style=${{ top: dp.y - 1 }}></div>`}
                    ${emp && html`<div className="notion-hint">Start writing, <code>/</code> for blocks, or <code>[[</code> to link standards…</div>`}
                    ${emp &&
                    html`<div className="ew-starter" onMouseDown=${(e) => e.stopPropagation()}>
                      <span>Quick start:</span>
                      ${tplKeys.slice(0, 3).map(
                        (tk) => html`<button type="button" key=${tk} onClick=${() => applyTemplate(tk)}>${tk}</button>`
                      )}
                      <button type="button" onClick=${() => dx.current && dx.current.click()}>Import .docx</button>
                    </div>`}
                  </${Fragment}>`}
            </div>`
          : isNews
          ? html`<div className="nf-reader-measure">
              <${ArticleBlocksView}
                htmlStr=${r.bodyHtml || ''}
                bodyMarkdown=${sourceText || r.body || ''}
                imgs=${{ ...imgs, ...loc.current }}
                usersByName=${usersByName}
              />
            </div>`
          : m.h
          ? html`<div
              className="prose"
              onClick=${(e) => {
                const tEl = e.target;
                const wikiEl = tEl.closest && tEl.closest('a.datum-wiki-lk');
                if (wikiEl && wikiEl.dataset.wikiId) {
                  e.preventDefault();
                  p.go && p.go(Number(wikiEl.dataset.wikiId));
                  return;
                }
                if (tEl.tagName === 'IMG') setZm(tEl.src);
                else {
                  const li = tEl.closest && tEl.closest('li.ck');
                  li && p.togChk && p.togChk(r.id, +li.dataset.k);
                }
              }}
              dangerouslySetInnerHTML=${{ __html: sanitizeHtml(m.h) }}
            ></div>`
          : html`<div className="empty"><b>Document is empty</b><span>Ask an author or Category Owner to populate content.</span></div>`}

        ${!isNews &&
        !isGuest &&
        p.req &&
        p.req.includes(r.id) &&
        html`<div className="ackb">
          ${p.acks && p.acks[r.id]
            ? html`<span className="okk"><${Ic} n="check" s=${18} /> Read & confirmed ${fmt(p.acks[r.id])}</span>`
            : html`<${Fragment}>
                <span>This document is marked as mandatory reading.</span>
                <button type="button" className="btn p" onClick=${() => p.ack(r.id)}>Confirm I have read it</button>
              </${Fragment}>`}
        </div>`}

        <div className="row rd-tags-row" style=${{ marginTop: 28 }}>
          ${(r.tags || []).map(
            (t) => html`<span key=${t} className="rd-tag">
              #${t}
              ${isEditing &&
              html`<button
                type="button"
                className="rd-tag-x"
                aria-label=${`Remove tag ${t}`}
                onClick=${() => updateMetaField({ tags: (r.tags || []).filter((x) => x !== t) })}
              >
                ×
              </button>`}
            </span>`
          )}
          ${isEditing &&
          (addingTag
            ? html`<input
                autoFocus
                className="rd-tag-inp"
                placeholder="tag + Enter"
                value=${newTag}
                onChange=${(e) => setNewTag(e.target.value)}
                onBlur=${commitNewTag}
                onKeyDown=${(e) => {
                  if (e.key === 'Enter' || e.key === ',') {
                    e.preventDefault();
                    commitNewTag();
                  } else if (e.key === 'Escape') {
                    setNewTag('');
                    setAddingTag(false);
                  }
                }}
              />`
            : html`<button type="button" className="rd-tag-add" onClick=${() => setAddingTag(true)}>+ Tag</button>`)}
        </div>

        ${backlinks.length > 0 &&
        html`<details className="rd-backlinks">
          <summary>
            <span>Backlinks (${backlinks.length})</span>
            <small>Standards, notes & resources referencing this page</small>
          </summary>
          <div className="rd-backlinks-list">
            ${backlinks.map(
              (b) => html`<button
                key=${`${b.kind}-${b.id}`}
                type="button"
                className="rd-backlink-chip"
                onClick=${() => {
                  if (b.kind === 'doc') p.go && p.go(b.id);
                  else if (b.kind === 'note' && p.onOpenNote) p.onOpenNote(b.id);
                  else if (b.kind === 'resource' && p.onOpenBrainSource)
                    p.onOpenBrainSource({ id: `res:${b.id}`, brainKind: 'resource', title: b.title });
                }}
              >
                <i className="rd-bl-dot" style=${{ background: b.color }} />
                <span className="rd-bl-title">${b.title}</span>
                <span className="rd-bl-sub">${b.sub}</span>
              </button>`
            )}
          </div>
        </details>`}

        ${(!isNews || hasImpact) && html`<${LocalImpactGraph} item=${r} res=${res} collapsedByDefault=${true} onRead=${p.go} onInfo=${p.info} />`}
      </div>

      ${!readerChatOpen &&
      tocItems.length > 1 &&
      html`<nav className="toc" aria-label="Contents">
        <b>Contents</b>
        ${tocItems.map(TL)}
      </nav>`}

      ${readerChatOpen &&
      html`<${Fragment}>
        <div
          className="rd-chat-scrim"
          aria-hidden="true"
          onClick=${() => setReaderChatOpen(false)}
        />
        <aside className="rd-chat-panel" role="complementary" aria-label="Document AI Assistant">
          <div className="rd-chat-head">
            <span className="rd-chat-title"><${Ic} n="spark" s=${13} /> Ask AI</span>
            <div className="seg" role="group" aria-label="Search scope">
              <button
                type="button"
                className=${readerChatScope === 'doc' ? 'on' : ''}
                onClick=${() => setReaderChatScope('doc')}
              >
                This doc
              </button>
              <button
                type="button"
                className=${readerChatScope === 'all' ? 'on' : ''}
                onClick=${() => setReaderChatScope('all')}
              >
                All library
              </button>
            </div>
            <div className="rd-chat-acts">
              ${p.onNewChat &&
              html`<button
                type="button"
                className="kspace-mini-btn"
                onClick=${() => p.onNewChat()}
                title="New conversation"
              >
                + New
              </button>`}
              <button
                type="button"
                className="kspace-pop-x"
                aria-label="Close AI panel"
                onClick=${() => setReaderChatOpen(false)}
              >
                <${Ic} n="x" s=${13} />
              </button>
            </div>
          </div>

          <div className="rd-chat-body">
            ${activeChat && activeChat.messages && activeChat.messages.length > 0
              ? html`<${ChatMessages}
                  messages=${activeChat.messages}
                  poolById=${poolById}
                  favs=${p.favs || []}
                  isGuest=${isGuest}
                  compact=${true}
                  onSelectSource=${handleReaderSource}
                  onOpenCard=${(id) => handleReaderSource({ id })}
                  onToggleFav=${p.tf}
                  onSaveToNote=${p.onSaveToNote}
                  onSaveToTask=${p.onSaveToTask}
                  onOpenNamingStudio=${p.onOpenNamingStudio}
                  onFlagGap=${p.onFlagGap}
                  endRef=${readerChatEndRef}
                />`
              : html`<div className="rd-chat-empty">
                  <b>Ask about this standard</b>
                  <p>Jump to matching sections (${'§'}), check naming rules, or search the library.</p>
                  <div className="rd-chat-prompts">
                    ${[
                      ['Summarize', `Summarize ${r.title}`],
                      ['Key rules', `What are the key rules and tolerances in ${r.title}?`],
                      ['Checklist', `List checklist items in ${r.title}`],
                    ].map(
                      ([label, q]) => html`<button
                        key=${label}
                        type="button"
                        className="kspace-pchip"
                        onClick=${() => sendReaderChat(q)}
                      >
                        ${label}
                      </button>`
                    )}
                  </div>
                </div>`}
          </div>

          <form
            className="rd-chat-form"
            onSubmit=${(e) => {
              e.preventDefault();
              sendReaderChat(readerChatInput);
            }}
          >
            <input
              type="text"
              value=${readerChatInput}
              onChange=${(e) => setReaderChatInput(e.target.value)}
              placeholder=${readerChatScope === 'doc'
                ? 'Ask about sections in this doc…'
                : 'Ask across all Datum standards…'}
              aria-label="Ask Datum AI"
            />
            <button type="submit" className="btn p sm" disabled=${!readerChatInput.trim()}>
              Ask
            </button>
          </form>
        </aside>
      </${Fragment}>`}
    </div>

    ${canEditItem &&
    html`<${Fragment}>
      <input
        ref=${dx}
        type="file"
        accept=".docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        hidden
        onChange=${(e) => {
          impDocx(e.target.files[0]);
          e.target.value = '';
        }}
      />
      <input
        ref=${fi}
        type="file"
        accept="image/*"
        multiple
        hidden
        onChange=${(e) => {
          addImgs([...e.target.files]);
          e.target.value = '';
        }}
      />
      <input
        ref=${covRef}
        type="file"
        accept="image/*"
        hidden
        onChange=${(e) => {
          e.target.files && e.target.files[0] && handleCoverUpload(e.target.files[0]);
          e.target.value = '';
        }}
      />
    </${Fragment}>`}

    ${portalRoot &&
    isEditing &&
    fb &&
    !sourceMode &&
    createPortal(
      fb.multi
        ? html`<div className="ewf" style=${{ left: fb.x + 'px', top: fb.y + 'px' }} onMouseDown=${(e) => e.preventDefault()}>
            <span className="ewf-count">${fb.count} blocks</span>
            ${V('m0')}
            ${Bt(
              html`<span className="ewf-turn">Turn into <span className="ewf-chv">▾</span></span>`,
              () => {
                const batch = getSelBlocks();
                if (!batch.length) return;
                closeMenus('bm');
                const pos = clampMenuPos(fb.x - 124, fb.y + 44, 248, 360);
                setBm({ el: batch[0], targets: batch, x: pos.left, y: pos.top, mode: 'turn', curType: blockTypeOf(batch[0]) });
              },
              'Turn selected blocks into…'
            )}
            ${Bt(
              'Duplicate',
              () => {
                const batch = getSelBlocks();
                batch.length && dup(batch[0]);
                clearSelBlocks();
                setFb(null);
              },
              'Duplicate blocks (Ctrl+D)'
            )}
            ${V('m1')}
            ${Bt(
              html`<span style=${{ color: '#ff453a', fontWeight: 600 }}>Delete</span>`,
              () => rm(),
              'Delete selected blocks (Backspace)'
            )}
          </div>`
        : html`<div className="ewf" style=${{ left: fb.x + 'px', top: fb.y + 'px' }}>
            ${Bt(
              html`<span className="ewf-turn"><${BlockGlyph} type="spark" size=${13} /> AI <span className="ewf-chv">▾</span></span>`,
              (e) => {
                const rect = e.currentTarget.getBoundingClientRect();
                setFbPop((o) =>
                  o && o.kind === 'ai'
                    ? null
                    : {
                        kind: 'ai',
                        x: Math.min(Math.max(rect.left + rect.width / 2, 124), innerWidth - 124),
                        y: Math.min(rect.bottom + 8, innerHeight - 210),
                      }
                );
              },
              'AI writing tools',
              fbPop && fbPop.kind === 'ai',
              'ewf-ai'
            )}
            ${V('a')}
            ${Bt(
              html`<span className="ewf-turn">${curBlkLabel} <span className="ewf-chv">▾</span></span>`,
              () => {
                const b = blockOf();
                if (!b) return;
                closeMenus('bm');
                const pos = clampMenuPos(fb.x - 124, fb.y + 44, 248, 360);
                setBm({ el: b, targets: [b], x: pos.left, y: pos.top, mode: 'turn', curType: curBlkKey });
              },
              'Turn into'
            )}
            ${V(0)}
            ${Bt(html`<b>B</b>`, () => exec('bold'), 'Bold (Ctrl+B)', fa.b)}
            ${Bt(html`<i style=${{ fontFamily: 'Georgia, serif', fontStyle: 'italic' }}>I</i>`, () => exec('italic'), 'Italic (Ctrl+I)', fa.i)}
            ${Bt(html`<u>U</u>`, () => exec('underline'), 'Underline (Ctrl+U)', fa.u)}
            ${Bt(html`<s>S</s>`, () => exec('strikeThrough'), 'Strikethrough (Ctrl+Shift+S)', fa.s)}
            ${Bt(html`<span style=${{ fontFamily: 'ui-monospace,monospace', fontSize: 12.5 }}>${'<>'}</span>`, () => wrapSelectionTag('code'), 'Inline Code (Ctrl+E)', fa.c)}
            ${Bt(
              html`<span className="ewf-clr-a"><span>A</span><i className="ewf-clr-bar" style=${{ background: (TEXT_COLORS.find((x) => x[0] === fa.tc) || [])[2] || 'var(--blue)' }}></i></span>`,
              (e) => {
                const rect = e.currentTarget.getBoundingClientRect();
                setFbPop((o) =>
                  o && o.kind === 'color'
                    ? null
                    : {
                        kind: 'color',
                        x: Math.min(Math.max(rect.left + rect.width / 2, 124), innerWidth - 124),
                        y: Math.min(rect.bottom + 8, innerHeight - 200),
                      }
                );
              },
              'Text color & highlight',
              Boolean(fa.h || (fa.tc && fa.tc !== 'default') || (fbPop && fbPop.kind === 'color'))
            )}
            ${V('al')}
            ${Bt(html`<${BlockGlyph} type="alL" size=${13} />`, () => applyAlign('left'), 'Align left', fa.al === 'left' || !fa.al)}
            ${Bt(html`<${BlockGlyph} type="alC" size=${13} />`, () => applyAlign('center'), 'Align center', fa.al === 'center')}
            ${Bt(html`<${BlockGlyph} type="alR" size=${13} />`, () => applyAlign('right'), 'Align right', fa.al === 'right')}
            ${V(1)}
            ${Bt(fa.a ? 'Unlink' : 'Link', link, 'Link (Ctrl+K)', fa.a)}
            ${Bt(html`<${BlockGlyph} type="clearfmt" size=${13} />`, clearFormatting, 'Clear formatting')}
          </div>`,
      portalRoot
    )}

    ${portalRoot &&
    isEditing &&
    fbPop &&
    !sourceMode &&
    createPortal(
      html`<div className="ewf-pop" style=${{ left: fbPop.x + 'px', top: fbPop.y + 'px' }} onMouseDown=${(e) => e.preventDefault()}>
        ${fbPop.kind === 'ai'
          ? html`<div className="ewf-pop-list">
              <div className="ewf-pop-hdr">Ask AI</div>
              ${AI_ACTIONS.map(
                ([ak, albl]) => html`<button type="button" key=${ak} onClick=${() => applyAiAction(ak)}>
                  <span className="ew-ico"><${BlockGlyph} type="spark" size=${13} /></span>
                  <span className="ew-lbl">${albl}</span>
                </button>`
              )}
            </div>`
          : html`<div>
              <div className="ewf-pop-hdr">Text color</div>
              <div className="ewf-swatches">
                ${TEXT_COLORS.map(
                  ([ck, clbl, cval]) => html`<button
                    type="button"
                    key=${ck}
                    title=${clbl}
                    className=${'ewf-sw' + ((fa.tc || 'default') === ck ? ' on' : '')}
                    style=${{ color: cval === 'inherit' ? 'var(--text)' : cval }}
                    onClick=${() => applyTextColor(ck)}
                  >
                    A
                  </button>`
                )}
              </div>
              <div className="ewf-pop-hdr">Highlight</div>
              <div className="ewf-swatches">
                ${HL_COLORS.map(
                  ([hk, hlbl, hbg]) => html`<button
                    type="button"
                    key=${hk}
                    title=${hlbl}
                    className=${'ewf-sw' + ((fa.h || 'none') === hk ? ' on' : '')}
                    style=${{ background: hbg }}
                    onClick=${() => applyHighlight(hk)}
                  >
                    ${hk === 'none' ? '∅' : ''}
                  </button>`
                )}
              </div>
            </div>`}
      </div>`,
      portalRoot
    )}

    ${portalRoot &&
    isEditing &&
    figAct &&
    !sourceMode &&
    createPortal(
      html`<div className="ew-figbar" style=${{ left: figAct.x + 'px', top: figAct.y + 'px' }} onMouseDown=${(e) => e.preventDefault()}>
        ${['50', '75', '100'].map(
          (w) => html`<button
            type="button"
            key=${w}
            className=${figAct.w === w ? 'on' : ''}
            onClick=${() => {
              const fg = figAct.fig;
              if (!fg || !fg.isConnected) return;
              if (w === '100') fg.removeAttribute('data-w');
              else fg.setAttribute('data-w', w);
              setFigAct({ ...figAct, w });
              sync();
            }}
          >
            ${w}%
          </button>`
        )}
        <button
          type="button"
          onClick=${() => {
            setZm(figAct.src);
            setFigAct(null);
          }}
        >
          Zoom
        </button>
        <button
          type="button"
          className="dng"
          onClick=${() => {
            const fg = figAct.fig;
            setFigAct(null);
            fg && fg.isConnected && rm(fg);
          }}
        >
          Delete
        </button>
      </div>`,
      portalRoot
    )}

    ${portalRoot && lasso && createPortal(html`<div className="ew-lasso" style=${{ left: lasso.left + 'px', top: lasso.top + 'px', width: lasso.width + 'px', height: lasso.height + 'px' }}></div>`, portalRoot)}

    ${portalRoot &&
    isEditing &&
    lk &&
    createPortal(
      html`<div className="ewf ewlk" style=${{ left: lk.x + 'px', top: lk.y + 'px' }}>
        <input
          autoFocus
          placeholder="Paste link & press Enter…"
          value=${lk.v}
          onChange=${(e) => setLk({ ...lk, v: e.target.value })}
          onKeyDown=${(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              applyLink(lk.v);
            }
            if (e.key === 'Escape') {
              e.preventDefault();
              e.stopPropagation();
              setLk(null);
              const rg = selR.current;
              if (rg && root.current) {
                root.current.focus();
                const s = getSelection();
                s.removeAllRanges();
                s.addRange(rg);
              }
            }
          }}
        />
        <button type="button" className="ewlk-btn" onClick=${() => applyLink(lk.v)}>Apply</button>
      </div>`,
      portalRoot
    )}

    ${portalRoot &&
    isEditing &&
    tb &&
    !sourceMode &&
    createPortal(
      html`<div className="ewf" style=${{ left: tb.x + 'px', top: tb.y + 'px' }}>
        ${Bt('+ Row', () => {
          const c = up('td,th');
          c && caret(addRow(c).cells[0]);
        })}
        ${Bt('+ Column', addCol)}
        ${V(1)}
        ${Bt('− Row', delRow)}
        ${Bt('− Column', delCol)}
        ${V(2)}
        ${Bt('Delete', delTbl)}
      </div>`,
      portalRoot
    )}

    ${portalRoot &&
    isEditing &&
    bm &&
    createPortal(
      html`<div className="ewbm" style=${{ left: bm.x + 'px', top: bm.y + 'px' }} onMouseDown=${(e) => e.preventDefault()}>
        <div className="ew-scroll">
          <div className="ew-mhdr">Turn into</div>
          ${TURN.map(
            (x) => html`<button type="button" key=${x[0]} onClick=${() => turn(x[0])}>
              <span className="ew-ico"><${BlockGlyph} type=${x[0]} size=${14} /></span>
              <span className="ew-lbl">${x[1]}</span>
              ${bm.curType === x[0] && html`<span className="ew-chk">✓</span>`}
            </button>`
          )}
          ${bm.mode === 'all' &&
          html`<${Fragment}>
            <div className="ew-mdiv"></div>
            <button
              type="button"
              onClick=${() => {
                dup(bm.el);
                setBm(null);
              }}
            >
              <span className="ew-ico"><${BlockGlyph} type="dup" size=${14} /></span>
              <span className="ew-lbl">Duplicate</span>
              <span className="ew-mk">Ctrl+D</span>
            </button>
            <button
              type="button"
              onClick=${() => {
                mv(bm.el, -1);
                setBm(null);
              }}
            >
              <span className="ew-ico"><${BlockGlyph} type="up" size=${14} /></span>
              <span className="ew-lbl">Move up</span>
            </button>
            <button
              type="button"
              onClick=${() => {
                mv(bm.el, 1);
                setBm(null);
              }}
            >
              <span className="ew-ico"><${BlockGlyph} type="down" size=${14} /></span>
              <span className="ew-lbl">Move down</span>
            </button>
            <button
              type="button"
              className="dng"
              onClick=${() => {
                rm(bm.el);
                setBm(null);
              }}
            >
              <span className="ew-ico"><${BlockGlyph} type="del" size=${14} /></span>
              <span className="ew-lbl">Delete block</span>
            </button>
          </${Fragment}>`}
        </div>
      </div>`,
      portalRoot
    )}

    ${portalRoot &&
    isEditing &&
    sl &&
    createPortal(
      html`<div className="ewsl" style=${{ left: sl.x + 'px', top: sl.y + 'px' }} onMouseDown=${(e) => e.preventDefault()}>
        <div className="ew-scroll">
          ${flt.length
            ? flt.map(
                (x, k) => html`<${Fragment} key=${x[0]}>
                  ${!sl.q && (k === 0 || flt[k - 1][3] !== x[3]) && html`<div className="ew-mhdr">${x[3]}</div>`}
                  <button
                    type="button"
                    className=${k === sl.i ? 'on' : ''}
                    onMouseEnter=${() => setSl((o) => (o && o.i !== k ? { ...o, i: k } : o))}
                    onClick=${() => pickCmd(x[0])}
                  >
                    <span className="ew-ico"><${BlockGlyph} type=${x[0]} size=${14} /></span>
                    <span className="ew-lbl">${x[1]}</span>
                    ${x[5] && html`<span className="ew-mk">${x[5]}</span>`}
                  </button>
                </${Fragment}>`
              )
            : html`<div className="ewno">No matching blocks</div>`}
        </div>
      </div>`,
      portalRoot
    )}

    ${portalRoot &&
    isEditing &&
    wiki &&
    createPortal(
      html`<div className="ewsl ewwiki" style=${{ left: wiki.x + 'px', top: wiki.y + 'px' }} onMouseDown=${(e) => e.preventDefault()}>
        <div className="ew-scroll">
          <div className="ew-mhdr">Link Standard ${wiki.q ? `· “${wiki.q}”` : ''}</div>
          ${wikiMatches.length
            ? wikiMatches.map(
                (doc, k) => html`<button
                  type="button"
                  key=${doc.id}
                  className=${k === wiki.i ? 'on' : ''}
                  onMouseEnter=${() => setWiki((o) => (o && o.i !== k ? { ...o, i: k } : o))}
                  onClick=${() => pickWiki(doc)}
                >
                  <span className="ew-ico" style=${{ borderColor: DC[doc.disc] || 'var(--line)' }}>
                    <${Ic} n=${doc.type || 'doc'} s=${13} />
                  </span>
                  <span className="ew-lbl">${doc.title}</span>
                  <span className="ew-mk">${doc.disc || 'Doc'}</span>
                </button>`
              )
            : html`<div className="ewno">No matching standards</div>`}
        </div>
      </div>`,
      portalRoot
    )}

    ${zm &&
    portalRoot &&
    createPortal(
      html`<div className="zoom" onClick=${() => setZm(null)}><img src=${zm} alt="" decoding="async" /></div>`,
      portalRoot
    )}
  </article>`;
}
