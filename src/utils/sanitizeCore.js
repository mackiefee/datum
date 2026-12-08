const EMBED_ALLOWLIST = new Map([
  ['www.youtube.com', /^\/embed\/[A-Za-z0-9_-]+/],
  ['youtube.com', /^\/embed\/[A-Za-z0-9_-]+/],
  ['www.youtube-nocookie.com', /^\/embed\/[A-Za-z0-9_-]+/],
  ['player.vimeo.com', /^\/video\/\d+/],
  ['www.loom.com', /^\/embed\/[A-Za-z0-9_-]+/],
  ['loom.com', /^\/embed\/[A-Za-z0-9_-]+/],
  ['www.figma.com', /^\/embed/],
  ['figma.com', /^\/embed/],
]);

export function safeUrl(
  raw,
  { allowMailto = true, allowUtk = false, allowDataImage = false } = {}
) {
  const s = String(raw == null ? '' : raw).trim();
  if (!s) return '';
  if (/[\u0000-\u001F\u007F"'<>`]/.test(s)) return '';

  // Relative same-origin paths (/doc..., #anchor) but never protocol-relative //evil.com
  if ((s.startsWith('/') && !s.startsWith('//')) || s.startsWith('#')) {
    return s;
  }

  if (allowUtk && /^utk:\/\/open\?/i.test(s)) {
    return s;
  }

  if (allowDataImage) {
    if (/^data:image\/(?:png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=]+$/i.test(s)) {
      return s;
    }
    if (s.toLowerCase().startsWith('data:')) return '';
  }

  if (allowMailto && /^mailto:[^\s@]+@[^\s@]+\.[^\s@]{2,}$/i.test(s)) {
    return s;
  }

  try {
    const parsed = new URL(s);
    const proto = parsed.protocol.toLowerCase();
    if (proto === 'https:' || proto === 'http:') {
      return parsed.toString();
    }
  } catch {
    return '';
  }
  return '';
}

export function safeEmbedUrl(raw) {
  const s = String(raw == null ? '' : raw).trim();
  if (!s || /[\u0000-\u001F\u007F"'<>`]/.test(s)) return '';
  try {
    const parsed = new URL(s);
    if (parsed.protocol.toLowerCase() !== 'https:') return '';
    const host = parsed.hostname.toLowerCase();
    const pathRe = EMBED_ALLOWLIST.get(host);
    if (!pathRe || !pathRe.test(parsed.pathname)) return '';
    return parsed.toString();
  } catch {
    return '';
  }
}

export function escapeXml(str) {
  return String(str == null ? '' : str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/**
 * Pure string HTML sanitizer for Edge runtime / SSR / server API payloads (no DOM dependency).
 */
export function stripUnsafeHtml(htmlStr) {
  let s = String(htmlStr == null ? '' : htmlStr);
  if (!s) return '';
  s = s.replace(/<\s*(script|style|iframe|object|embed|form|input|textarea|select|button|base|meta|link|svg|math)\b[^>]*>[\s\S]*?<\s*\/\s*\1\s*>/gi, '');
  s = s.replace(/<\s*(script|style|iframe|object|embed|form|input|textarea|select|button|base|meta|link|svg|math)\b[^>]*\/?>/gi, '');
  s = s.replace(/\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '');
  s = s.replace(/\s+srcdoc\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '');
  s = s.replace(/\s+formaction\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)/gi, '');
  s = s.replace(/\s+(href|src)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))/gi, (m, attr, dq, sq, uq) => {
    const rawVal = dq !== undefined ? dq : sq !== undefined ? sq : uq;
    const isSrc = attr.toLowerCase() === 'src';
    const clean = safeUrl(rawVal, {
      allowMailto: !isSrc,
      allowUtk: !isSrc,
      allowDataImage: isSrc,
    });
    return clean ? ` ${attr}="${escapeXml(clean)}"` : ` ${attr}="#"`;
  });
  return s;
}
