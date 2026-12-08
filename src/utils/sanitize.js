import DOMPurify from 'dompurify';
import { escapeXml, safeEmbedUrl, safeUrl, stripUnsafeHtml } from './sanitizeCore.js';

export { escapeXml, safeEmbedUrl, safeUrl, stripUnsafeHtml };

let hookRegistered = false;

const FORBID_TAGS = [
  'script',
  'style',
  'iframe',
  'object',
  'embed',
  'form',
  'input',
  'textarea',
  'select',
  'button',
  'base',
  'meta',
  'link',
  'svg',
  'math',
];

const FORBID_ATTR = [
  'onerror',
  'onload',
  'onclick',
  'onmouseover',
  'onfocus',
  'onblur',
  'onmouseenter',
  'onmouseleave',
  'srcdoc',
  'formaction',
];

const ADD_ATTR = [
  'target',
  'rel',
  'data-wiki-id',
  'data-id',
  'data-w',
  'data-k',
  'data-hl',
  'data-c',
  'data-blk',
  'data-ph',
  'contenteditable',
  'loading',
  'decoding',
  'open',
];

export function sanitizeHtml(htmlStr) {
  const raw = String(htmlStr == null ? '' : htmlStr);
  if (!raw) return '';
  if (typeof window === 'undefined' || !DOMPurify || typeof DOMPurify.sanitize !== 'function') {
    return stripUnsafeHtml(raw);
  }
  if (!hookRegistered && typeof DOMPurify.addHook === 'function') {
    hookRegistered = true;
    DOMPurify.addHook('afterSanitizeAttributes', (node) => {
      if (!node || typeof node.getAttribute !== 'function') return;
      if (node.hasAttribute('href')) {
        const cleanHref = safeUrl(node.getAttribute('href'), { allowMailto: true, allowUtk: true });
        if (!cleanHref) {
          node.removeAttribute('href');
        } else {
          node.setAttribute('href', cleanHref);
          if (/^https?:/i.test(cleanHref)) {
            node.setAttribute('rel', 'noopener noreferrer');
          }
        }
      }
      if (node.hasAttribute('src')) {
        const cleanSrc = safeUrl(node.getAttribute('src'), { allowMailto: false, allowDataImage: true });
        if (!cleanSrc) {
          node.removeAttribute('src');
        } else {
          node.setAttribute('src', cleanSrc);
        }
      }
    });
  }
  return DOMPurify.sanitize(raw, {
    FORBID_TAGS,
    FORBID_ATTR,
    ADD_ATTR,
    ALLOWED_URI_REGEXP: /^(?:(?:https?|mailto|utk):|\/(?!\/)|#|data:image\/(?:png|jpeg|jpg|webp|gif);base64,)/i,
  });
}
