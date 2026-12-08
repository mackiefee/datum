import { html, Fragment, useState, useMemo, useEffect, useRef } from '../../lib/react.js';
import { DC, ST, TY, TODAY, can, isDocType } from '../../config/constants.js';
import { db } from '../../lib/db.js';
import { fmt } from '../../utils/format.js';
import { plain } from '../../utils/markdown.js';
import { safeUrl } from '../../utils/sanitizeCore.js';
import { Ic, DatumMark } from '../../components/Icon.js';
import { Avatar, Pill } from '../../components/Badge.js';
import { ActionMenuButton } from '../../components/Select.js';
import { NEWS_CATEGORIES, BENTO_STAT_PHOTO, BENTO_WIDE_PHOTO } from '../../config/newsCategories.js';
import { resolveMediaUrl } from '../../utils/newsMarkdown.js';
import { ArticleBlocksView, parseArticleBlocks } from './ArticleBlocksView.js';

export { ArticleBlocksView, parseArticleBlocks };

const STORAGE_META_KEY = 'kb2-news-meta-v1';
const PAGE_SIZE = 9;

const CAT_BY_ID = new Map(NEWS_CATEGORIES.map((c) => [c.id, c]));

function findCleanBackdrop(post, imgs = {}) {
  const htmlStr = String((post && post.bodyHtml) || '');
  const figImgs = [
    ...htmlStr.matchAll(
      /<figure[^>]*>[\s\S]*?<img[^>]+src="([^"]+)"[^>]*>(?:<figcaption>([\s\S]*?)<\/figcaption>)?/gi
    ),
  ];
  const slideHit = figImgs.find((m) => /slide-/i.test(m[2] || '') && !/Screenshot/i.test(m[1] || ''));
  if (slideHit && slideHit[1]) return { src: slideHit[1], isCleanPhoto: true };

  const cleanHit = figImgs.find((m) => {
    const src = m[1] || '';
    const cap = m[2] || '';
    return (
      src &&
      !/comment-photo|video/i.test(cap) &&
      !/Quote|Project%20info|Service|Screenshot/i.test(src)
    );
  });
  if (cleanHit && cleanHit[1]) return { src: cleanHit[1], isCleanPhoto: true };

  return { src: resolveMediaUrl((post && post.cover) || '', imgs), isCleanPhoto: false };
}

function resolveHeroBackdrop(post, imgs = {}) {
  const hit = findCleanBackdrop(post, imgs);
  return hit.src || resolveMediaUrl((post && post.cover) || '', imgs) || BENTO_WIDE_PHOTO;
}

function parseReadMinutes(readTime) {
  const m = String(readTime || '').match(/\d+/);
  return m ? Number(m[0]) : 2;
}

function getPageNumbers(current, total) {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);
  if (current <= 4) return [1, 2, 3, 4, 5, '…', total];
  if (current >= total - 3) return [1, '…', total - 4, total - 3, total - 2, total - 1, total];
  return [1, '…', current - 1, current, current + 1, '…', total];
}

function extractDocCover(doc, imgs = {}) {
  if (!doc) return '';
  if (Array.isArray(doc.publicAttachments) && doc.publicAttachments.length) {
    const key = doc.publicAttachments[0];
    if (imgs && imgs[key]) return imgs[key];
  }
  const body = String(doc.body || '');
  const m = body.match(/!\[[^\]]*\]\((?:img:([a-zA-Z0-9_-]+)|((?:https?:\/\/|\/)[^)\s]+))\)/);
  if (!m) return '';
  if (m[1]) return (imgs && imgs[m[1]]) || '';
  return m[2] || '';
}

function getDocDiffInfo(doc) {
  const vers = Array.isArray(doc?.v) ? doc.v : [];
  if (!vers.length) return { verLabel: 'v1', latestNote: doc?.desc || '', prevNote: '', changedLines: [] };
  const cur = vers[vers.length - 1];
  const prev = vers.length > 1 ? vers[vers.length - 2] : null;
  let changedLines = [];
  if (prev && prev.body && cur.body && prev.body !== cur.body) {
    const prevSet = new Set(
      String(prev.body)
        .split(/\r?\n/)
        .map((l) => l.trim())
        .filter((l) => l.length > 8)
    );
    changedLines = String(cur.body)
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => l.length > 8 && !l.startsWith('![') && !prevSet.has(l))
      .slice(0, 4);
  }
  return {
    verLabel: `v${cur.n || vers.length}`,
    latestBy: cur.by || doc.author || '',
    latestDate: cur.d || doc.upd || '',
    latestNote: cur.note || doc.desc || 'Updated standard content',
    prevVerLabel: prev ? `v${prev.n || vers.length - 1}` : '',
    prevNote: prev ? prev.note || '' : '',
    changedLines,
  };
}

export function NewsfeedView({
  docs = [],
  scriptLinks = [],
  imgs = {},
  users = [],
  userName = '',
  role = 'Member',
  isGuest = false,
  effectiveLayer = 'all',
  projectFilter = 'all',
  projects = [],
  onProjectFilterChange,
  externalQuery = '',
  activities = [],
  requiredIds = [],
  acks = [],
  favs = [],
  onAck,
  onToggleFav,
  onOpenDoc,
  onInspectDoc,
  onOpenNamingStudio,
  onSaveToNote,
  onSaveToTask,
  onOpenBrainSheet,
  onCreateNewsPost,
  onEditNewsPost,
  onDeleteNewsPost,
  onSelectViewMode,
  flash,
}) {
  const [catTab, setCatTab] = useState('all'); // 'all' | 'projects' | 'technical' | 'personalities' | 'company' | 'pulse' | 'saved'
  const [heroIdx, setHeroIdx] = useState(0);
  const [authorFilter, setAuthorFilter] = useState('');
  const [sortBy, setSortBy] = useState('newest'); // 'newest' | 'featured' | 'readtime'
  const [feedQuery, setFeedQuery] = useState('');
  const [page, setPage] = useState(1);
  const [expandedDiffIds, setExpandedDiffIds] = useState(() => new Set());
  const [copiedCodeId, setCopiedCodeId] = useState(null);
  const gridTopRef = useRef(null);

  const [metaState, setMetaState] = useState(() =>
    db.load(STORAGE_META_KEY, { reactions: {}, savedIds: [], comments: {} }) || {
      reactions: {},
      savedIds: [],
      comments: {},
    }
  );

  useEffect(() => {
    db.save(STORAGE_META_KEY, metaState);
  }, [metaState]);

  useEffect(() => {
    setPage(1);
  }, [catTab, authorFilter, sortBy, effectiveLayer, projectFilter, externalQuery, feedQuery]);

  const docById = useMemo(() => new Map((docs || []).map((d) => [Number(d.id), d])), [docs]);
  const usersByName = useMemo(() => new Map((users || []).map((u) => [u.name, u])), [users]);

  const allNewsPosts = useMemo(() => {
    return (docs || [])
      .filter((d) => d && d.type === 'news' && !(isGuest && d.status !== 'Approved'))
      .map((d) => ({
        ...d,
        category: d.feedCategory || d.category || 'company',
        kind: d.feedKind || d.kind || 'article',
        summary: d.desc !== undefined ? d.desc : d.summary || '',
        date: d.upd || d.date || TODAY,
        dept: d.disc || d.dept || 'VDC',
        linkedDocIds: Array.isArray(d.linkedDocIds)
          ? d.linkedDocIds
          : Array.isArray(d.links)
          ? d.links.map((l) => Number(Array.isArray(l) ? l[0] : l.to)).filter(Number.isFinite)
          : [],
        status: d.status === 'Approved' ? 'Published' : d.status || 'Draft',
      }))
      .sort((a, b) => {
        if (Boolean(a.pinned) !== Boolean(b.pinned)) return a.pinned ? -1 : 1;
        return String(b.date || '').localeCompare(String(a.date || ''));
      });
  }, [docs, isGuest]);

  const publishedStoryCount = useMemo(
    () => allNewsPosts.filter((p) => p.status !== 'Draft' && p.kind !== 'update').length,
    [allNewsPosts]
  );

  // Live Datum KB Pulse entries (Approved Standards, Scripts & Tools, Starter Kits, Team Activities)
  const kbPulseEntries = useMemo(() => {
    const items = [];
    const standardDocs = (docs || [])
      .filter((d) => d && isDocType(d.type) && d.status === 'Approved' && d.title && String(d.title).trim())
      .sort((a, b) => String(b.upd || '').localeCompare(String(a.upd || '')))
      .slice(0, 10);

    standardDocs.forEach((doc) => {
      const diff = getDocDiffInfo(doc);
      const commentList = Array.isArray(doc.c) ? doc.c : [];
      items.push({
        id: `pulse-doc-${doc.id}`,
        feedType: 'standard-release',
        date: doc.upd || TODAY,
        author: diff.latestBy || doc.author || 'Datum Team',
        disc: doc.disc || 'VDC',
        project: doc.tags && doc.tags[0] ? doc.tags[0] : 'General',
        title: doc.title,
        summary: doc.desc || '',
        previewImg: extractDocCover(doc, imgs),
        diff,
        doc,
        commentCount: commentList.length,
        latestComment: commentList[commentList.length - 1] || null,
      });
    });

    (scriptLinks || []).slice(0, 4).forEach((entry) => {
      items.push({
        id: `pulse-script-${entry.id}`,
        feedType: 'script-release',
        date: (entry.upd || TODAY).slice(0, 10),
        author: entry.source === 'mine' ? userName || 'You' : entry.raw?.author || 'Andrii Lytvynov',
        disc: 'VDC',
        project: entry.project || 'General',
        title: entry.title,
        summary: entry.notes || entry.url || 'Automation script or resource link',
        snippet: entry.snippet || '',
        url: entry.url || '',
        entry,
      });
    });

    (activities || [])
      .filter((a) => a && a.targetTitle && !String(a.action || '').includes('Signed in'))
      .slice(0, 6)
      .forEach((act) => {
        const doc = act.targetType === 'item' ? docById.get(Number(act.targetId)) : null;
        items.push({
          id: `pulse-act-${act.id}`,
          feedType: 'activity',
          date: act.at || TODAY,
          author: act.actor || 'Team',
          disc: doc ? doc.disc : 'VDC',
          project: 'General',
          title: `${act.actor || 'Teammate'} ${String(act.action || '').toLowerCase()} “${act.targetTitle}”`,
          summary: act.note || (doc ? doc.desc : ''),
          doc,
          act,
        });
      });

    return items.sort((a, b) => String(b.date || '').localeCompare(String(a.date || '')));
  }, [docs, imgs, scriptLinks, activities, docById, userName]);

  const favSet = useMemo(() => new Set((favs || []).map((x) => Number(x))), [favs]);
  const legacySavedSet = useMemo(() => new Set(metaState.savedIds || []), [metaState.savedIds]);
  const isPostSaved = (postOrId) => {
    const obj = typeof postOrId === 'object' && postOrId !== null ? postOrId : allNewsPosts.find((x) => x.id === postOrId);
    const idVal = obj ? obj.id : postOrId;
    if (favSet.has(Number(idVal)) || legacySavedSet.has(idVal)) return true;
    return Boolean(obj && obj.newsSeedKey && legacySavedSet.has(obj.newsSeedKey));
  };

  const canCreateOrEdit = !isGuest && can.createDraft(role);

  const toggleSavePost = (postId) => {
    if (onToggleFav && Number.isFinite(Number(postId))) {
      onToggleFav(Number(postId));
    } else {
      setMetaState((prev) => {
        const cur = Array.isArray(prev.savedIds) ? prev.savedIds : [];
        const next = cur.includes(postId) ? cur.filter((x) => x !== postId) : [postId, ...cur];
        return { ...prev, savedIds: next };
      });
    }
  };

  const openStory = (post) => {
    if (!post) return;
    if (onOpenDoc) onOpenDoc(post.id);
    else if (onEditNewsPost) onEditNewsPost(post);
  };

  const qTrim = String(feedQuery || externalQuery || '').trim();
  const qLow = qTrim.toLowerCase();
  const activeProjLow = projectFilter && projectFilter !== 'all' ? projectFilter.trim().toLowerCase() : '';
  const userLow = String(userName || '').trim().toLowerCase();

  const matchesText = (obj) => {
    if (authorFilter && String(obj.author || '') !== authorFilter) return false;
    if (effectiveLayer === 'mine') {
      const isMineAuthor = userLow && String(obj.author || '').toLowerCase() === userLow;
      const isSaved = obj.id && isPostSaved(obj);
      if (!isMineAuthor && !isSaved) return false;
    }
    if (activeProjLow) {
      const hayProj = `${obj.project || ''} ${obj.title || ''} ${obj.summary || ''} ${(obj.tags || []).join(' ')}`.toLowerCase();
      if (!hayProj.includes(activeProjLow)) return false;
    }
    if (qLow) {
      const hayAll = `${obj.title || ''} ${obj.summary || ''} ${obj.author || ''} ${obj.category || ''} ${obj.disc || ''} ${(obj.tags || []).join(' ')} ${plain(obj.body || obj.bodyHtml || '').slice(0, 2000)}`.toLowerCase();
      if (!hayAll.includes(qLow)) return false;
    }
    return true;
  };

  const filteredPosts = useMemo(() => {
    return allNewsPosts
      .filter((p) => {
        if (catTab === 'pulse') return false;
        if (catTab === 'saved') return isPostSaved(p);
        if (catTab !== 'all' && p.category !== catTab) return false;
        return true;
      })
      .filter(matchesText);
  }, [allNewsPosts, catTab, favSet, legacySavedSet, authorFilter, effectiveLayer, userLow, activeProjLow, qLow]);

  const filteredPulse = useMemo(() => {
    const quickUpdates = allNewsPosts
      .filter((p) => p.kind === 'update')
      .filter(matchesText)
      .map((p) => ({
        id: p.id,
        feedType: 'quick-update',
        date: p.date,
        pinned: Boolean(p.pinned),
        post: p,
      }));
    const pulseMatched = kbPulseEntries.filter(matchesText);
    return [...quickUpdates, ...pulseMatched].sort((a, b) => {
      if (Boolean(a.pinned) !== Boolean(b.pinned)) return a.pinned ? -1 : 1;
      return String(b.date || '').localeCompare(String(a.date || ''));
    });
  }, [allNewsPosts, kbPulseEntries, authorFilter, effectiveLayer, userLow, activeProjLow, qLow]);

  const showHeroBanner =
    catTab !== 'pulse' &&
    catTab !== 'saved' &&
    !qLow &&
    !authorFilter &&
    !activeProjLow &&
    effectiveLayer !== 'mine';

  // Top 4 Hero Slides using clean, un-texted wide photography (Horizone Blog pattern)
  const featuredStories = useMemo(() => {
    const pool = allNewsPosts.filter(
      (p) => p.status !== 'Draft' && p.kind !== 'update' && (p.cover || findCleanBackdrop(p, imgs).isCleanPhoto)
    );
    const sorted = [...pool].sort((a, b) => {
      const aClean = findCleanBackdrop(a, imgs).isCleanPhoto ? 1 : 0;
      const bClean = findCleanBackdrop(b, imgs).isCleanPhoto ? 1 : 0;
      if (aClean !== bClean) return bClean - aClean;
      const aProj = a.category === 'projects' && a.featured ? 1 : 0;
      const bProj = b.category === 'projects' && b.featured ? 1 : 0;
      if (aProj !== bProj) return bProj - aProj;
      if (Boolean(a.featured) !== Boolean(b.featured)) return a.featured ? -1 : 1;
      return String(b.date || '').localeCompare(String(a.date || ''));
    });
    return sorted.slice(0, 4);
  }, [allNewsPosts, imgs]);

  const safeHeroIdx = featuredStories.length ? heroIdx % featuredStories.length : 0;
  const activeHeroPost = featuredStories[safeHeroIdx] || null;

  // Editorial 3x3 Grid Stories (excludes quick updates unless viewing Saved; excludes Hero slides on 'all')
  const gridStories = useMemo(() => {
    const heroIds =
      showHeroBanner && catTab === 'all' ? new Set(featuredStories.map((x) => x.id)) : new Set();
    const base = filteredPosts.filter(
      (p) => (catTab === 'saved' ? true : p.kind !== 'update') && !heroIds.has(p.id)
    );
    if (sortBy === 'featured') {
      return [...base].sort((a, b) => {
        if (Boolean(a.featured) !== Boolean(b.featured)) return a.featured ? -1 : 1;
        return String(b.date || '').localeCompare(String(a.date || ''));
      });
    }
    if (sortBy === 'readtime') {
      return [...base].sort((a, b) => {
        const diff = parseReadMinutes(b.readTime) - parseReadMinutes(a.readTime);
        if (diff !== 0) return diff;
        return String(b.date || '').localeCompare(String(a.date || ''));
      });
    }
    return base;
  }, [filteredPosts, showHeroBanner, catTab, featuredStories, sortBy]);

  const totalPages = Math.max(1, Math.ceil(gridStories.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const visibleGridStories = gridStories.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);
  const pageNumbers = useMemo(() => getPageNumbers(safePage, totalPages), [safePage, totalPages]);

  const goToPage = (nextPage) => {
    const clamped = Math.max(1, Math.min(nextPage, totalPages));
    setPage(clamped);
    if (gridTopRef.current && gridTopRef.current.scrollIntoView) {
      gridTopRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const copySnippetText = (id, text) => {
    if (!text) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(() => {});
    }
    setCopiedCodeId(id);
    setTimeout(() => setCopiedCodeId((cur) => (cur === id ? null : cur)), 1600);
    flash && flash('Copied to clipboard');
  };

  const toggleDiffExpand = (id) => {
    setExpandedDiffIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const renderStoryCard = (p) => {
    const cat = CAT_BY_ID.get(p.category) || NEWS_CATEGORIES[3];
    const isSaved = isPostSaved(p);
    const authorUser = usersByName.get(p.author);
    const coverSrc = resolveMediaUrl(p.cover, imgs);
    return html`<article
      key=${p.id}
      className="nf-story-card"
      role="button"
      tabIndex="0"
      onClick=${(e) => {
        if (e.target.closest('button')) return;
        openStory(p);
      }}
      onKeyDown=${(e) => e.key === 'Enter' && openStory(p)}
    >
      <div className="nf-story-media" style=${{ '--cc': p.accentColor || cat.color }}>
        ${coverSrc
          ? html`<img src=${coverSrc} alt=${p.title} loading="lazy" />`
          : html`<div className="nf-fallback-cover" style=${{ '--cc': p.accentColor || cat.color }}>
              <${DatumMark} s=${26} />
              <span>${cat.label}</span>
            </div>`}
        <span className="nf-media-cat">${cat.label}</span>
        <div className="nf-media-top-right">
          ${!isGuest &&
          html`<button
            type="button"
            className=${'nf-story-save' + (isSaved ? ' on' : '')}
            aria-label=${isSaved ? 'Remove bookmark' : 'Save story'}
            onClick=${(e) => {
              e.stopPropagation();
              toggleSavePost(p.id);
            }}
          >
            <${Ic} n="star" s=${13} f=${isSaved} />
          </button>`}
          <span className="nf-media-arrow" aria-hidden="true">↗</span>
        </div>
      </div>

      <div className="nf-story-body">
        <div className="nf-story-meta">
          ${p.status === 'Draft' && html`<span className="pill" style=${{ '--c': '#ff9f0a' }}>Draft</span>`}
          <span>${fmt(p.date)}</span>
          ${p.readTime &&
          html`<${Fragment}>
            <span className="nf-meta-dot">•</span>
            <span>${p.readTime} read</span>
          </${Fragment}>`}
        </div>
        <h3>${p.title || 'Untitled post'}</h3>
        <p>${p.summary}</p>
        <div className="nf-story-foot">
          <button
            type="button"
            className="nf-story-author"
            title="Filter by author"
            onClick=${(e) => {
              e.stopPropagation();
              p.author && setAuthorFilter((cur) => (cur === p.author ? '' : p.author));
            }}
          >
            <${Avatar} user=${authorUser} name=${p.author} size="sm" />
            <span>${p.author}</span>
          </button>
        </div>
      </div>
    </article>`;
  };

  const activeCategoryObj = CAT_BY_ID.get(catTab);
  const gridHeading =
    catTab === 'pulse'
      ? 'Workspace Pulse'
      : catTab === 'saved'
      ? 'Saved Stories'
      : authorFilter
      ? `Stories by ${authorFilter}`
      : qTrim
      ? `Results for “${qTrim}”`
      : activeCategoryObj
      ? activeCategoryObj.label
      : 'Blog & Stories';

  const gridSubtitle =
    catTab === 'pulse'
      ? 'Live standard revisions, Revit automation releases, and team activity.'
      : authorFilter
      ? `${gridStories.length} published ${gridStories.length === 1 ? 'story' : 'stories'} by ${authorFilter} · Click again to reset.`
      : 'Behind-the-scenes project case studies, BIM engineering workflows, and team stories from across your workspace.';

  return html`<div className="nf-shell datum-page">
    <header className="datum-page-head">
      <div className="datum-page-head-l">
        <h1 className="datum-page-title">Newsfeed</h1>
        <p className="datum-page-sub">${gridSubtitle}</p>
      </div>

      <div className="datum-page-acts">
        <${ActionMenuButton}
          ariaLabel="Feed options"
          title="Sort, Project & Filter options"
          active=${sortBy !== 'newest' || (projectFilter && projectFilter !== 'all') || Boolean(authorFilter)}
          sections=${[
            catTab !== 'pulse' && {
              title: 'Sort',
              items: [
                ['newest', 'Newest'],
                ['featured', 'Featured'],
                ['readtime', 'Read time'],
              ].map(([k, lbl]) => ({
                key: 'sort-' + k,
                label: lbl,
                checked: sortBy === k,
                onClick: () => setSortBy(k),
              })),
            },
            !isGuest &&
              projects.length > 0 &&
              onProjectFilterChange && {
                title: 'Project',
                items: [
                  {
                    key: 'proj-all',
                    label: 'All projects',
                    checked: !projectFilter || projectFilter === 'all',
                    onClick: () => onProjectFilterChange('all'),
                  },
                  ...projects.map((pr) => ({
                    key: 'proj-' + pr,
                    label: pr,
                    checked: projectFilter === pr,
                    onClick: () => onProjectFilterChange(projectFilter === pr ? 'all' : pr),
                  })),
                ],
              },
            authorFilter && {
              title: 'Active filter',
              items: [
                {
                  key: 'clr-author',
                  label: `Clear author (${authorFilter})`,
                  icon: 'x',
                  onClick: () => setAuthorFilter(''),
                },
              ],
            },
          ].filter(Boolean)}
        />
        ${canCreateOrEdit &&
        html`<button
          type="button"
          className="btn sm p nf-new-btn"
          onClick=${() => onCreateNewsPost && onCreateNewsPost()}
        >
          <${Ic} n="plus" s=${14} />
          <span>New Post</span>
        </button>`}
      </div>
    </header>

    ${showHeroBanner &&
    activeHeroPost &&
    (() => {
      const p = activeHeroPost;
      const cat = CAT_BY_ID.get(p.category) || NEWS_CATEGORIES[0];
      const authorUser = usersByName.get(p.author);
      const isSaved = isPostSaved(p);
      const backdropSrc = resolveHeroBackdrop(p, imgs);
      return html`<section
        className="nf-hero-banner"
        aria-label="Featured editorial story"
        role="button"
        tabIndex="0"
        onClick=${(e) => {
          if (e.target.closest('button')) return;
          openStory(p);
        }}
        onKeyDown=${(e) => {
          if (e.key === 'Enter' && !e.target.closest('button')) openStory(p);
        }}
      >
        ${backdropSrc
          ? html`<img key=${p.id} className="nf-hero-img nf-hero-slide-in" src=${backdropSrc} alt=${p.title} />`
          : html`<div className="nf-hero-img nf-hero-fallback" style=${{ '--cc': p.accentColor || cat.color }} aria-hidden="true" />`}
        <div className="nf-hero-shade" aria-hidden="true" />

        ${!isGuest &&
        html`<button
          type="button"
          className=${'nf-hero-save' + (isSaved ? ' on' : '')}
          aria-label=${isSaved ? 'Remove bookmark' : 'Save featured story'}
          onClick=${(e) => {
            e.stopPropagation();
            toggleSavePost(p.id);
          }}
        >
          <${Ic} n="star" s=${15} f=${isSaved} />
        </button>`}

        <div key=${`ov-${p.id}`} className="nf-hero-overlay nf-hero-ov-in">
          <div className="nf-hero-left">
            <span className="nf-hero-cat">${cat.label}</span>
            <h1>${p.title}</h1>
            <p>${p.summary}</p>
            ${featuredStories.length > 1 &&
            html`<div className="nf-hero-pager" role="group" aria-label="Featured story slides">
              <div className="nf-hero-dots" role="tablist" aria-label="Select featured story">
                ${featuredStories.map(
                  (fs, idx) => html`<button
                    key=${fs.id}
                    type="button"
                    role="tab"
                    aria-selected=${idx === safeHeroIdx}
                    aria-label=${`Featured story ${idx + 1}: ${fs.title}`}
                    className=${'nf-hero-dot' + (idx === safeHeroIdx ? ' on' : '')}
                    onClick=${(e) => {
                      e.stopPropagation();
                      setHeroIdx(idx);
                    }}
                  />`
                )}
              </div>
              <div className="nf-hero-arrows">
                <button
                  type="button"
                  className="nf-hero-arrow prev"
                  aria-label="Previous featured story"
                  onClick=${(e) => {
                    e.stopPropagation();
                    setHeroIdx((i) => (i - 1 + featuredStories.length) % featuredStories.length);
                  }}
                >
                  <${Ic} n="chev" s=${13} />
                </button>
                <button
                  type="button"
                  className="nf-hero-arrow next"
                  aria-label="Next featured story"
                  onClick=${(e) => {
                    e.stopPropagation();
                    setHeroIdx((i) => (i + 1) % featuredStories.length);
                  }}
                >
                  <${Ic} n="chev" s=${13} />
                </button>
              </div>
            </div>`}
          </div>

          <div className="nf-hero-right">
            <button
              type="button"
              className="nf-hero-author"
              title="Filter by author"
              onClick=${(e) => {
                e.stopPropagation();
                p.author && setAuthorFilter((cur) => (cur === p.author ? '' : p.author));
              }}
            >
              <${Avatar} user=${authorUser} name=${p.author} size="sm" />
              <b>${p.author}</b>
            </button>
            <div className="nf-hero-date">
              ${fmt(p.date)}${p.readTime ? ` • ${p.readTime} read` : ''}
            </div>
          </div>
        </div>
      </section>`;
    })()}

    <div ref=${gridTopRef} className="datum-toolbar">
      <div className="datum-toolbar-l">
        <div className="seg nf-seg" role="tablist" aria-label="Newsfeed categories">
          ${[
            ['all', 'All'],
            ['projects', 'Projects'],
            ['technical', 'Tech & Tools'],
            ['personalities', 'People & Inside'],
            ['company', 'Company'],
            ['pulse', 'KB Pulse'],
            ...(!isGuest ? [['saved', 'Saved']] : []),
          ].map(
            ([k, lbl]) => html`<button
              key=${k}
              type="button"
              role="tab"
              aria-selected=${catTab === k}
              className=${catTab === k ? 'on' : ''}
              onClick=${() => setCatTab(k)}
            >
              ${lbl}
            </button>`
          )}
        </div>
      </div>

      <div className="datum-toolbar-r">
        <div className="pl-search">
          <${Ic} n="search" s=${14} />
          <input
            type="search"
            placeholder="Search stories…"
            value=${feedQuery}
            onChange=${(e) => setFeedQuery(e.target.value)}
          />
          ${feedQuery &&
          html`<button type="button" className="pl-search-clr" aria-label="Clear search" onClick=${() => setFeedQuery('')}>
            <${Ic} n="x" s=${11} />
          </button>`}
        </div>
      </div>
    </div>

    ${catTab === 'pulse'
      ? html`<section className="nf-pulse-sec" aria-label="Workspace Knowledge Base Pulse">
          ${filteredPulse.length > 0
            ? html`<div className="nf-pulse-stream">
                ${filteredPulse.map((entry) => {
                  if (entry.feedType === 'quick-update') {
                    const p = entry.post;
                    const cat = CAT_BY_ID.get(p.category) || NEWS_CATEGORIES[1];
                    const linked = (p.linkedDocIds || []).map((id) => docById.get(Number(id))).filter(Boolean);
                    const authorUser = usersByName.get(p.author);
                    return html`<article key=${p.id} className="nf-pulse-row is-update">
                      <div className="nf-pulse-row-top">
                        <div className="nf-author-mini">
                          <${Avatar} user=${authorUser} name=${p.author} size="sm" />
                          <span><b>${p.author}</b> · ${p.dept || 'Team'} · ${fmt(p.date)}</span>
                        </div>
                        <span className="nf-cat-pill" style=${{ '--cc': cat.color }}>${cat.label}</span>
                      </div>
                      <h3 onClick=${() => openStory(p)}>${p.title}</h3>
                      <p>${p.summary}</p>
                      ${p.codeSnippet &&
                      html`<div className="nf-snippet-row">
                        <code>${p.codeSnippet}</code>
                        <button
                          type="button"
                          className="kspace-mini-btn"
                          onClick=${() => copySnippetText(p.id, p.codeSnippet)}
                        >
                          ${copiedCodeId === p.id ? 'Copied!' : 'Copy'}
                        </button>
                      </div>`}
                      <div className="nf-pulse-row-foot">
                        <div className="nf-hero-tags">
                          ${linked.map(
                            (d) => html`<button
                              key=${d.id}
                              type="button"
                              className="nf-tag-lk"
                              onClick=${() => onOpenDoc && onOpenDoc(d.id)}
                            >
                              #${d.id} · ${d.title}
                            </button>`
                          )}
                        </div>
                        ${(p.newsSeedKey === 'news-update-naming-137' || p.id === 'news-update-naming-137') &&
                        onOpenNamingStudio &&
                        html`<button type="button" className="btn sm p" onClick=${() => onOpenNamingStudio('')}>
                          Naming Studio ↗
                        </button>`}
                      </div>
                    </article>`;
                  }

                  if (entry.feedType === 'standard-release') {
                    const { doc, diff, previewImg, commentCount, latestComment } = entry;
                    const isExpanded = expandedDiffIds.has(entry.id);
                    const isBookmarked = favs.includes(doc.id);
                    return html`<article key=${entry.id} className="nf-pulse-row">
                      <div className="nf-pulse-row-top">
                        <div className="nf-pulse-id">
                          <span className="nf-pulse-tag">Standard · ${diff.verLabel}</span>
                          <span className="nf-cat-pill" style=${{ '--cc': DC[doc.disc] || '#0a84ff' }}>${doc.disc}</span>
                          <span className="nf-meta-txt">${fmt(doc.upd)}</span>
                        </div>
                        <${Pill} s=${doc.status} />
                      </div>
                      <div className=${'nf-pulse-grid' + (previewImg ? ' has-img' : '')}>
                        <div className="nf-pulse-body">
                          <h3 onClick=${() => onOpenDoc && onOpenDoc(doc.id)}>${doc.title}</h3>
                          <p>${doc.desc || diff.latestNote}</p>
                          ${(diff.latestNote || diff.changedLines.length > 0) &&
                          html`<button
                            type="button"
                            className=${'nf-diff-toggle' + (isExpanded ? ' on' : '')}
                            onClick=${() => toggleDiffExpand(entry.id)}
                          >
                            <span>What changed in ${diff.verLabel}</span>
                            <${Ic} n="chev" s=${11} />
                          </button>`}
                          ${isExpanded &&
                          html`<div className="nf-diff-box">
                            <div className="nf-diff-meta">
                              <strong>${diff.latestBy || doc.author}</strong> · ${diff.latestNote}
                            </div>
                            ${diff.changedLines.length > 0 &&
                            html`<ul>
                              ${diff.changedLines.map((line, i) => html`<li key=${i}>${line}</li>`)}
                            </ul>`}
                          </div>`}
                          ${latestComment &&
                          html`<div className="nf-pulse-cmt">
                            <b>${latestComment.by || 'Team'}:</b> ${latestComment.t || latestComment.txt || latestComment.text || ''}
                          </div>`}
                        </div>
                        ${previewImg &&
                        html`<div className="nf-pulse-thumb" onClick=${() => onOpenDoc && onOpenDoc(doc.id)}>
                          <img src=${previewImg} alt=${doc.title} loading="lazy" />
                        </div>`}
                      </div>
                      <div className="nf-pulse-row-foot">
                        <span className="nf-meta-txt">
                          By ${diff.latestBy || doc.author || 'Owner'}${commentCount > 0 ? ` · ${commentCount} ${commentCount === 1 ? 'comment' : 'comments'}` : ''}
                        </span>
                        <div className="nf-pulse-acts">
                          ${!isGuest &&
                          onToggleFav &&
                          html`<button
                            type="button"
                            className=${'kspace-mini-btn' + (isBookmarked ? ' on' : '')}
                            onClick=${() => onToggleFav(doc.id)}
                          >
                            <${Ic} n="star" s=${11} f=${isBookmarked} />
                          </button>`}
                          <button type="button" className="btn sm p" onClick=${() => onOpenDoc && onOpenDoc(doc.id)}>
                            Open Standard ↗
                          </button>
                        </div>
                      </div>
                    </article>`;
                  }

                  if (entry.feedType === 'script-release') {
                    const { entry: sc, snippet, url } = entry;
                    const copyTarget = snippet || url || sc.notes || '';
                    return html`<article key=${entry.id} className="nf-pulse-row">
                      <div className="nf-pulse-row-top">
                        <div className="nf-pulse-id">
                          <span className="nf-pulse-tag is-scr">Script & Tool</span>
                          <span className="nf-meta-txt">${sc.project || 'VDC'} · ${fmt(entry.date)}</span>
                        </div>
                        <div className="nf-pulse-acts">
                          ${copyTarget &&
                          html`<button
                            type="button"
                            className="kspace-mini-btn"
                            onClick=${() => copySnippetText(entry.id, copyTarget)}
                          >
                            ${copiedCodeId === entry.id ? 'Copied!' : 'Copy Script'}
                          </button>`}
                          ${sc.source === 'team' &&
                          onOpenDoc &&
                          html`<button type="button" className="btn sm p" onClick=${() => onOpenDoc(sc.rawId)}>
                            Open ↗
                          </button>`}
                        </div>
                      </div>
                      <h3>${sc.title}</h3>
                      <p>${sc.notes || sc.url || 'Workspace automation resource'}</p>
                      ${snippet &&
                      html`<div className="nf-snippet-row">
                        <code>${snippet.split('\n').slice(0, 2).join(' · ')}</code>
                      </div>`}
                    </article>`;
                  }

                  return html`<article key=${entry.id} className="nf-act-row">
                    <i className="pl-std-dot" style=${{ background: DC[entry.disc] || 'var(--blue)' }} />
                    <div className="nf-act-mid">
                      <b>${entry.title}</b>
                      <span>${entry.summary || fmt(entry.date)}</span>
                    </div>
                    ${entry.doc &&
                    onOpenDoc &&
                    html`<button type="button" className="kspace-mini-btn" onClick=${() => onOpenDoc(entry.doc.id)}>
                      Open ↗
                    </button>`}
                  </article>`;
                })}
              </div>`
            : html`<div className="empty" style=${{ padding: '64px 20px' }}>
                <${Ic} n="feed" s=${30} />
                <b>No workspace updates match your filter</b>
              </div>`}
        </section>`
      : html`<section key=${`nf-grid-${catTab}-${safePage}-${sortBy}`} className="nf-grid-sec" aria-label=${gridHeading}>
          ${visibleGridStories.length > 0
            ? html`<div className="nf-stories-grid">
                ${visibleGridStories.map((p) => renderStoryCard(p))}
              </div>`
            : html`<div className="empty" style=${{ padding: '64px 20px' }}>
                <${Ic} n="feed" s=${32} />
                <b>No stories match this filter</b>
                <span>Try switching categories, clearing search, or publish a new update for the team.</span>
                <div style=${{ display: 'flex', gap: 8, marginTop: 10 }}>
                  ${(catTab !== 'all' || authorFilter) &&
                  html`<button
                    type="button"
                    className="btn"
                    onClick=${() => {
                      setCatTab('all');
                      setAuthorFilter('');
                    }}
                  >
                    Show all
                  </button>`}
                  ${canCreateOrEdit &&
                  html`<button type="button" className="btn p" onClick=${() => onCreateNewsPost && onCreateNewsPost()}>
                    <${Ic} n="plus" s=${14} /> New Post
                  </button>`}
                </div>
              </div>`}

          ${totalPages > 1 &&
          html`<nav className="nf-pagination" aria-label="Newsfeed pages">
            <button
              type="button"
              className="nf-page-btn nf-page-nav prev"
              aria-label="Previous page"
              disabled=${safePage <= 1}
              onClick=${() => goToPage(safePage - 1)}
            >
              <${Ic} n="chev" s=${13} />
            </button>
            ${pageNumbers.map((item, idx) =>
              item === '…'
                ? html`<span key=${`dots-${idx}`} className="nf-page-dots" aria-hidden="true">…</span>`
                : html`<button
                    key=${item}
                    type="button"
                    aria-current=${item === safePage ? 'page' : undefined}
                    className=${'nf-page-btn' + (item === safePage ? ' on' : '')}
                    onClick=${() => goToPage(item)}
                  >
                    ${item}
                  </button>`
            )}
            <button
              type="button"
              className="nf-page-btn nf-page-nav next"
              aria-label="Next page"
              disabled=${safePage >= totalPages}
              onClick=${() => goToPage(safePage + 1)}
            >
              <${Ic} n="chev" s=${13} />
            </button>
          </nav>`}

          <section className="nf-bottom-bento" aria-label="Editorial highlights">
            <div className="nf-bento-col">
              ${canCreateOrEdit &&
              html`<div className="nf-bento-dark">
                <div className="nf-bento-ico">
                  <${Ic} n="pencil" s=${16} />
                </div>
                <h3>Share a team story or project milestone</h3>
                <p>Publish a Behind the Project case study, career milestone, or engineering insight for the team.</p>
                <button
                  type="button"
                  className="nf-bento-cta"
                  onClick=${() => onCreateNewsPost && onCreateNewsPost()}
                >
                  <span>Write a Story</span>
                  <span aria-hidden="true">→</span>
                </button>
              </div>`}

              <div
                className="nf-bento-stat"
                role="button"
                tabIndex="0"
                onClick=${() => {
                  setCatTab('all');
                  goToPage(1);
                }}
                onKeyDown=${(e) => e.key === 'Enter' && setCatTab('all')}
              >
                <img src=${BENTO_STAT_PHOTO} alt="" loading="lazy" />
                <div className="nf-bento-stat-shade" aria-hidden="true" />
                <div className="nf-bento-stat-in">
                  <span>Published Stories & Case Studies</span>
                  <strong>${publishedStoryCount}</strong>
                </div>
              </div>
            </div>

            <div className="nf-bento-wide">
              <img src=${BENTO_WIDE_PHOTO} alt="" loading="lazy" />
              <div className="nf-bento-wide-shade" aria-hidden="true" />
              <div className="nf-bento-wide-in">
                <h3>Behind the Project — how our teams coordinate and deliver landmark buildings</h3>
                <button
                  type="button"
                  className="nf-bento-wide-cta"
                  onClick=${() => {
                    setCatTab('projects');
                    if (gridTopRef.current && gridTopRef.current.scrollIntoView) {
                      gridTopRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
                    }
                  }}
                >
                  <span>Explore Project Stories</span>
                  <span aria-hidden="true">→</span>
                </button>
              </div>
            </div>
          </section>
        </section>`}
  </div>`;
}
