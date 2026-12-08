const UID_RE = /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}-[0-9a-fA-F]{8}$/;
const BIDI_PERCENT_RE = /%(?:E2%80%8[B-F]|E2%80%A[A-E]|E2%81%A[0-9]|EF%BB%BF)/gi;
const BIDI_CHAR_RE = /[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]/g;
const UTK_QUERY_KEYS = new Set(['m', 't', 'k', 'u', 'n', 'v']);

export const REVIT_LINK_KINDS = {
  view: { label: 'Revit View', short: 'View', color: '#0a84ff', icon: 'eye' },
  sheet: { label: 'Revit Sheet', short: 'Sheet', color: '#5e5ce6', icon: 'doc' },
  elem: { label: 'Revit Element', short: 'Element', color: '#30d158', icon: 'layers' },
  room: { label: 'Revit Room', short: 'Room', color: '#bf5af2', icon: 'map' },
};

function cleanVisible(val) {
  return String(val || '').replace(BIDI_CHAR_RE, '').trim();
}

function cleanRawQuery(raw) {
  return String(raw || '')
    .replace(BIDI_PERCENT_RE, '')
    .replace(BIDI_CHAR_RE, '')
    .replace(/%20/gi, '+')
    .replace(/ /g, '+')
    .replace(/^[?#]+/, '');
}

/**
 * Parse a Datum /open#... URL, search+hash pair, or utk://open?... URI
 * while keeping raw '+'-encoded utkQuery intact with zero spaces, %20, or bidi chars.
 */
export function parseRevitLinkUrl(inputUrlOrSearch, hashStr = '') {
  if (!inputUrlOrSearch && !hashStr) return null;

  let raw = cleanRawQuery(hashStr);
  if (!raw && typeof inputUrlOrSearch === 'string') {
    const src = inputUrlOrSearch.trim();
    if (!src) return null;
    const isExternalNonOpen =
      /^https?:\/\//i.test(src) &&
      !/[?#/]open(?:[?#]|$)/i.test(src) &&
      !/[?&#]k=(view|sheet|elem|room)\b/i.test(src);
    if (isExternalNonOpen) return null;

    const hashIdx = src.indexOf('#');
    if (hashIdx >= 0 && hashIdx < src.length - 1) {
      raw = cleanRawQuery(src.slice(hashIdx + 1));
    } else {
      const qIdx = src.indexOf('?');
      if (qIdx >= 0) {
        raw = cleanRawQuery(src.slice(qIdx + 1));
      } else if (!/^utk:\/\//i.test(src) && !/^https?:\/\//i.test(src) && !src.startsWith('/')) {
        raw = cleanRawQuery(src);
      }
    }
  }

  if (!raw) return null;

  const cleanParts = [];
  const utkParts = [];
  for (const part of raw.split('&')) {
    if (!part) continue;
    const eqIdx = part.indexOf('=');
    const keyLower = (eqIdx >= 0 ? part.slice(0, eqIdx) : part).trim().toLowerCase();
    cleanParts.push(part);
    if (UTK_QUERY_KEYS.has(keyLower)) {
      utkParts.push(part);
    }
  }

  const cleanFullRaw = cleanParts.join('&');
  const sp = new URLSearchParams(cleanFullRaw);
  const k = cleanVisible(sp.get('k')).toLowerCase();
  const u = cleanVisible(sp.get('u'));
  if (!REVIT_LINK_KINDS[k] || !UID_RE.test(u)) return null;

  const m = cleanVisible(sp.get('m')).slice(0, 80);
  const t = cleanVisible(sp.get('t')).slice(0, 120);
  const n = cleanVisible(sp.get('n')).slice(0, 120);
  const rawV = cleanVisible(sp.get('v'));
  const v = rawV && UID_RE.test(rawV) ? rawV : '';
  const c = cleanVisible(sp.get('c')).slice(0, 80);
  const f = cleanVisible(sp.get('f')).slice(0, 120);
  const tp = cleanVisible(sp.get('tp')).slice(0, 120);

  const utkQuery = utkParts.join('&');
  const utkUri = `utk://open?${utkQuery}`;
  const origin =
    typeof window !== 'undefined' && window.location && window.location.origin
      ? window.location.origin
      : '';
  const webUrl = `${origin}/open#${cleanFullRaw}`;

  return { m, t, k, u, n, v, c, f, tp, cleanFullRaw, utkUri, webUrl };
}
