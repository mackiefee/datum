import { html, useState, useMemo } from '../../lib/react.js';
import { escapeXml, safeEmbedUrl, safeUrl, sanitizeHtml } from '../../utils/sanitize.js';
import { Ic } from '../../components/Icon.js';
import { Avatar } from '../../components/Badge.js';
import {
  cleanCaptionMarker,
  extractQuoteBlockData,
  groupSequentialBlocks,
  isQuestionHeadingNode,
  isWebflowQuoteGraphic,
  parseListFeatureItems,
  parseNewsMarkdownBlocks,
  resolveMediaUrl,
} from '../../utils/newsMarkdown.js';

function serializeAnswerPara(node) {
  const innerTxt = (node.textContent || '').replace(/\u200d|\u00a0/g, ' ').trim();
  if (!innerTxt && !node.querySelector('img, iframe, a')) return '';
  const trimmedChildNodes = Array.from(node.childNodes).filter(
    (n) => !(n.nodeType === 3 && !n.textContent.replace(/\u200d|\u00a0/g, '').trim())
  );
  const clone = node.cloneNode(true);
  if (
    trimmedChildNodes.length === 1 &&
    trimmedChildNodes[0].nodeType === 1 &&
    /^(em|i)$/i.test(trimmedChildNodes[0].tagName) &&
    !(innerTxt.length < 60 && /^[-–—]/.test(innerTxt))
  ) {
    const onlyEm = Array.from(clone.children).find((c) => /^(em|i)$/i.test(c.tagName));
    if (onlyEm) clone.innerHTML = onlyEm.innerHTML;
  }
  clone.querySelectorAll &&
    clone.querySelectorAll('a').forEach((a) => {
      const href = a.getAttribute('href') || '';
      const clean = safeUrl(href, { allowUtk: true });
      if (!clean) {
        a.removeAttribute('href');
        return;
      }
      a.setAttribute('href', clean);
      if (/^https?:/i.test(clean) || /^mailto:/i.test(clean)) {
        a.setAttribute('target', '_blank');
        a.setAttribute('rel', 'noopener noreferrer');
      }
    });
  return sanitizeHtml(clone.outerHTML || '');
}

export function parseArticleBlocks(htmlStr = '', opts = {}) {
  const mdBody = String((opts && opts.bodyMarkdown) || '').trim();
  const imgs = (opts && opts.imgs) || {};
  if (mdBody) {
    return parseNewsMarkdownBlocks(mdBody, imgs);
  }
  const raw = String(htmlStr || '').trim();
  if (!raw) return [];
  if (!/<[a-z][\s\S]*>/i.test(raw)) {
    return parseNewsMarkdownBlocks(raw, imgs);
  }
  if (typeof DOMParser === 'undefined') {
    return [{ type: 'html', html: sanitizeHtml(raw) }];
  }

  const doc = new DOMParser().parseFromString(raw, 'text/html');
  const rawBlocks = [];
  let htmlBuf = [];
  let pendingCommentPhoto = '';

  const flushProse = () => {
    const joined = htmlBuf.join('').trim();
    htmlBuf = [];
    if (joined) rawBlocks.push({ type: 'prose', html: joined });
  };

  const flushPendingPhotoIfUnused = () => {
    if (pendingCommentPhoto) {
      rawBlocks.push({ type: 'image', src: pendingCommentPhoto, caption: '' });
      pendingCommentPhoto = '';
    }
  };

  const children = Array.from(doc.body.childNodes);
  for (let i = 0; i < children.length; i++) {
    const node = children[i];
    if (node.nodeType === 3) {
      const txt = node.textContent.replace(/\u200d|\u00a0/g, ' ').trim();
      if (txt) {
        flushPendingPhotoIfUnused();
        htmlBuf.push(`<p>${escapeXml(txt)}</p>`);
      }
      continue;
    }
    if (node.nodeType !== 1) continue;
    const tag = node.tagName.toLowerCase();

    if (tag === 'figure') {
      const iframe = node.querySelector('iframe');
      if (iframe && iframe.getAttribute('src')) {
        const cleanEmbed = safeEmbedUrl(iframe.getAttribute('src'));
        if (cleanEmbed) {
          flushProse();
          flushPendingPhotoIfUnused();
          rawBlocks.push({
            type: 'video',
            embedUrl: cleanEmbed,
            title: iframe.getAttribute('title') || 'Video',
          });
        }
        continue;
      }

      const img = node.querySelector('img');
      if (img && img.getAttribute('src')) {
        const src = safeUrl(img.getAttribute('src'), { allowMailto: false, allowDataImage: true });
        if (!src || isWebflowQuoteGraphic(src)) continue;

        const capEl = node.querySelector('figcaption');
        const capText = capEl ? (capEl.textContent || '').trim() : '';

        if (/\[comment-photo[^\]]*\]/i.test(capText)) {
          flushProse();
          flushPendingPhotoIfUnused();
          pendingCommentPhoto = src;
          continue;
        }

        const slideMatch = capText.match(/\[(slide-[^\]]+)\]/i);
        if (slideMatch) {
          flushProse();
          flushPendingPhotoIfUnused();
          const groupKey = slideMatch[1].toLowerCase();
          const caption = cleanCaptionMarker(capText);
          const prev = rawBlocks[rawBlocks.length - 1];
          if (prev && prev.type === 'carousel' && prev.group === groupKey) {
            prev.slides.push({ src, caption });
          } else {
            rawBlocks.push({
              type: 'carousel',
              group: groupKey,
              slides: [{ src, caption }],
            });
          }
          continue;
        }

        if (/\[video\]/i.test(capText) || node.getAttribute('data-video-url')) {
          flushProse();
          flushPendingPhotoIfUnused();
          const capLink = capEl && capEl.querySelector('a');
          const urlFromText = (capText.match(/https?:\/\/\S+/) || [])[0] || '';
          const videoUrl = safeUrl(
            node.getAttribute('data-video-url') || (capLink && capLink.getAttribute('href')) || urlFromText,
            { allowMailto: false }
          );
          let caption = cleanCaptionMarker(capText);
          if (videoUrl) caption = caption.replace(videoUrl, '').replace(/^\s*\|\s*/, '').trim();
          rawBlocks.push({ type: 'videoLink', url: videoUrl, poster: src, caption });
          continue;
        }

        flushProse();
        flushPendingPhotoIfUnused();
        rawBlocks.push({
          type: 'image',
          src,
          caption: cleanCaptionMarker(capText),
        });
        continue;
      }
    }

    if (tag === 'blockquote') {
      flushProse();
      const qBlock = extractQuoteBlockData(node, pendingCommentPhoto);
      pendingCommentPhoto = '';
      rawBlocks.push(qBlock);
      continue;
    }

    if (tag === 'ul') {
      const feat = parseListFeatureItems(node);
      if (feat) {
        flushProse();
        flushPendingPhotoIfUnused();
        rawBlocks.push(feat);
        continue;
      }
    }

    const headInfo = isQuestionHeadingNode(node);
    if (headInfo) {
      flushProse();
      flushPendingPhotoIfUnused();
      if (headInfo.isQuestion) {
        const paras = [];
        let j = i + 1;
        while (j < children.length) {
          const nxt = children[j];
          if (nxt.nodeType === 3) {
            const nt = nxt.nodeValue.replace(/\u200d|\u00a0/g, ' ').trim();
            if (nt) paras.push(`<p>${escapeXml(nt)}</p>`);
            j++;
            continue;
          }
          if (nxt.nodeType !== 1) {
            j++;
            continue;
          }
          const nTag = nxt.tagName.toLowerCase();
          if (nTag !== 'p' || isQuestionHeadingNode(nxt)) break;
          const pHtml = serializeAnswerPara(nxt);
          if (pHtml) paras.push(pHtml);
          j++;
        }
        if (paras.length) {
          const bodyHtml = paras.join('');
          rawBlocks.push({
            type: 'qa',
            question: headInfo.text,
            paragraphs: paras,
            plainLength: bodyHtml.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().length,
            bodyHtml,
          });
          i = j - 1;
          continue;
        }
      }
      rawBlocks.push({
        type: 'heading',
        level: headInfo.level,
        text: headInfo.text,
        html: escapeXml(headInfo.text),
        isQuestion: false,
      });
      continue;
    }

    if (tag === 'p') {
      const pHtml = serializeAnswerPara(node);
      if (pHtml) {
        flushPendingPhotoIfUnused();
        htmlBuf.push(pHtml);
      }
      continue;
    }

    flushPendingPhotoIfUnused();
    const cleanOuter = sanitizeHtml(node.outerHTML || '');
    if (cleanOuter) htmlBuf.push(cleanOuter);
  }

  flushPendingPhotoIfUnused();
  flushProse();

  return groupSequentialBlocks(rawBlocks);
}

function ArticleCarousel({ slides = [] }) {
  const [idx, setIdx] = useState(0);
  if (!slides.length) return null;
  const safeIdx = Math.max(0, Math.min(idx, slides.length - 1));
  const cur = slides[safeIdx];
  const curSrc = safeUrl(cur.src, { allowMailto: false, allowDataImage: true });
  const step = (delta) => setIdx((i) => (i + delta + slides.length) % slides.length);

  return html`<div className="nf-carousel" role="region" aria-label="Article image gallery">
    <div className="nf-car-stage">
      ${curSrc && html`<img src=${curSrc} alt=${cur.caption || `Slide ${safeIdx + 1} of ${slides.length}`} loading="lazy" />`}
      ${slides.length > 1 &&
      html`<button
        type="button"
        className="nf-car-nav prev"
        aria-label="Previous slide"
        onClick=${() => step(-1)}
      >
        <${Ic} n="chev" s=${16} />
      </button>`}
      ${slides.length > 1 &&
      html`<button
        type="button"
        className="nf-car-nav next"
        aria-label="Next slide"
        onClick=${() => step(1)}
      >
        <${Ic} n="chev" s=${16} />
      </button>`}
      <span className="nf-car-cnt">${safeIdx + 1} / ${slides.length}</span>
    </div>
    ${(cur.caption || slides.length > 1) &&
    html`<div className="nf-car-foot">
      ${cur.caption ? html`<span className="nf-car-cap">${cur.caption}</span>` : html`<span className="nf-car-cap">Project gallery</span>`}
      ${slides.length > 1 &&
      slides.length <= 16 &&
      html`<div className="nf-car-dots" role="tablist" aria-label="Select slide">
        ${slides.map(
          (_, sIdx) => html`<button
            key=${sIdx}
            type="button"
            className=${'nf-car-dot' + (sIdx === safeIdx ? ' on' : '')}
            aria-label=${`Slide ${sIdx + 1}`}
            aria-selected=${sIdx === safeIdx}
            onClick=${() => setIdx(sIdx)}
          />`
        )}
      </div>`}
    </div>`}
  </div>`;
}

function QuoteCard({ q, usersByName }) {
  const [expanded, setExpanded] = useState(false);
  const paras = Array.isArray(q.paragraphs) && q.paragraphs.length ? q.paragraphs : [q.bodyHtml || ''];
  const isLong = paras.length > 2 || (q.plainLength || 0) > 420;
  const shownHtml = isLong && !expanded ? paras.slice(0, 2).join('') : q.bodyHtml || paras.join('');
  const authorUser = usersByName && q.authorName ? usersByName.get(q.authorName) || null : null;

  return html`<article className=${'nf-quote-card is-' + (q.variant || 'basic')}>
    <div className="nf-quote-head">
      ${q.photoSrc
        ? html`<div className="nf-quote-photo">
            <img src=${q.photoSrc} alt=${q.authorName || 'Teammate'} loading="lazy" />
          </div>`
        : html`<${Avatar} user=${authorUser} name=${q.authorName || 'Datum Team'} size="sm" />`}
      <div className="nf-quote-meta">
        <strong>${q.authorName || 'Team Perspective'}</strong>
        <span>${q.authorRole || (q.authorName ? 'Teammate' : 'Editorial highlight')}</span>
      </div>
      <span className="nf-quote-mark" aria-hidden="true">“</span>
    </div>

    <div
      className=${'nf-quote-prose' + (isLong && !expanded && paras.length <= 2 ? ' is-clamped' : '')}
      dangerouslySetInnerHTML=${{ __html: sanitizeHtml(shownHtml) }}
    />

    ${isLong &&
    html`<button
      type="button"
      className="nf-quote-more"
      aria-expanded=${expanded}
      onClick=${() => setExpanded((v) => !v)}
    >
      ${expanded ? 'Show less ▴' : 'Read full note ▾'}
    </button>`}
  </article>`;
}

function QaCard({ qa }) {
  const [expanded, setExpanded] = useState(false);
  const paras = Array.isArray(qa.paragraphs) && qa.paragraphs.length ? qa.paragraphs : [qa.bodyHtml || ''];
  const isLong = paras.length > 2 || (qa.plainLength || 0) > 520;
  const shownHtml = isLong && !expanded ? paras.slice(0, 2).join('') : qa.bodyHtml || paras.join('');

  return html`<article className="nf-qa-card">
    <div className="nf-qa-head">
      <span className="nf-qa-badge">${qa.index ? `Q${qa.index}` : 'Q'}</span>
      <h4 className="nf-qa-title">${qa.question}</h4>
    </div>

    <div
      className=${'nf-qa-body' + (isLong && !expanded && paras.length <= 2 ? ' is-clamped' : '')}
      dangerouslySetInnerHTML=${{ __html: sanitizeHtml(shownHtml) }}
    />

    ${isLong &&
    html`<button
      type="button"
      className="nf-quote-more"
      aria-expanded=${expanded}
      onClick=${() => setExpanded((v) => !v)}
    >
      ${expanded ? 'Show less ▴' : 'Read full answer ▾'}
    </button>`}
  </article>`;
}

export function ArticleBlocksView({ htmlStr = '', bodyMarkdown = '', imgs = {}, usersByName }) {
  const blocks = useMemo(
    () => parseArticleBlocks(htmlStr, { bodyMarkdown, imgs }),
    [htmlStr, bodyMarkdown, imgs]
  );
  return html`<div className="nf-article-blocks">
    ${blocks.map((blk, bIdx) => {
      if (blk.type === 'carousel') {
        return html`<${ArticleCarousel} key=${`car-${bIdx}`} slides=${blk.slides} />`;
      }
      if (blk.type === 'qa') {
        return html`<${QaCard} key=${`qa-${bIdx}`} qa=${blk} />`;
      }
      if (blk.type === 'section') {
        return html`<section key=${`sec-${bIdx}`} className="nf-section-card">
          ${blk.heading &&
          html`<div className="nf-section-head">
            ${blk.index > 0 && html`<span className="nf-section-num">${String(blk.index).padStart(2, '0')}</span>`}
            <h3 className="nf-section-title">${blk.heading}</h3>
          </div>`}
          <div className="nf-section-body" dangerouslySetInnerHTML=${{ __html: sanitizeHtml(blk.bodyHtml) }} />
        </section>`;
      }
      if (blk.type === 'callout') {
        const title = blk.variant === 'tip' ? 'Tip' : blk.variant === 'warn' ? 'Warning' : 'Note';
        return html`<div key=${`cal-${bIdx}`} className=${'nf-callout-card is-' + (blk.variant || 'note')}>
          <b>${title}</b>
          <div dangerouslySetInnerHTML=${{ __html: sanitizeHtml(blk.bodyHtml) }} />
        </div>`;
      }
      if (blk.type === 'featureList') {
        return html`<div key=${`fl-${bIdx}`} className="nf-feature-grid">
          ${blk.items.map(
            (it, fIdx) => html`<div key=${fIdx} className="nf-feature-card">
              <span className="nf-feature-dot" aria-hidden="true" />
              <div className="nf-feature-copy">
                ${it.title && html`<strong>${it.title}</strong>`}
                ${it.bodyHtml && html`<span dangerouslySetInnerHTML=${{ __html: sanitizeHtml(it.bodyHtml) }} />`}
              </div>
            </div>`
          )}
        </div>`;
      }
      if (blk.type === 'quoteGroup') {
        return html`<div key=${`qg-${bIdx}`} className="nf-quote-grid">
          ${blk.quotes.map((q, qIdx) => html`<${QuoteCard} key=${qIdx} q=${q} usersByName=${usersByName} />`)}
        </div>`;
      }
      if (blk.type === 'quote') {
        return html`<${QuoteCard} key=${`q-${bIdx}`} q=${blk} usersByName=${usersByName} />`;
      }
      if (blk.type === 'video') {
        const cleanEmbed = safeEmbedUrl(blk.embedUrl);
        if (!cleanEmbed) return null;
        return html`<div key=${`vid-${bIdx}`} className="nf-video-wrap">
          <iframe
            src=${cleanEmbed}
            title=${blk.title || 'Embedded video'}
            sandbox="allow-scripts allow-same-origin allow-presentation allow-popups"
            referrerPolicy="strict-origin-when-cross-origin"
            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
          />
        </div>`;
      }
      if (blk.type === 'videoLink') {
        const cleanVideoUrl = safeUrl(blk.url, { allowMailto: false }) || '#';
        const cleanPoster = safeUrl(blk.poster, { allowMailto: false, allowDataImage: true });
        return html`<a
          key=${`vdl-${bIdx}`}
          className="nf-video-poster"
          href=${cleanVideoUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          ${cleanPoster && html`<img src=${cleanPoster} alt=${blk.caption || 'Watch video'} loading="lazy" />`}
          <span className="nf-video-play">
            <span className="nf-play-tri" />
            <span>Watch video ↗</span>
          </span>
          ${blk.caption && html`<span className="nf-video-cap">${blk.caption}</span>`}
        </a>`;
      }
      if (blk.type === 'image') {
        const resolved = safeUrl(resolveMediaUrl(blk.src, imgs), { allowMailto: false, allowDataImage: true });
        if (!resolved) return null;
        return html`<figure key=${`img-${bIdx}`} className="nf-figure">
          <img src=${resolved} alt=${blk.caption || 'Article image'} loading="lazy" />
          ${blk.caption && html`<figcaption>${blk.caption}</figcaption>`}
        </figure>`;
      }
      return html`<div key=${`html-${bIdx}`} className="nf-prose" dangerouslySetInnerHTML=${{ __html: sanitizeHtml(blk.html) }} />`;
    })}
  </div>`;
}
