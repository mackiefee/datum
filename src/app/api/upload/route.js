import {
  authenticateEdgeRequest,
  getSupabaseAdmin,
  isEditorOrAbove,
  safeServerError,
} from '../../../lib/edgeAuth.js';
import { checkRateLimit, clientIpKey } from '../../../lib/rateLimit.js';

export const runtime = 'edge';

const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
const ALLOWED_MIMES = new Map([
  ['image/webp', 'webp'],
  ['image/jpeg', 'jpg'],
  ['image/jpg', 'jpg'],
  ['image/png', 'png'],
  ['image/gif', 'gif'],
]);
const EXT_TO_MIME = {
  webp: 'image/webp',
  jpg: 'image/jpeg',
  jpeg: 'image/jpeg',
  png: 'image/png',
  gif: 'image/gif',
};

function jsonResp(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
  });
}

function decodeDataUrlImage(dataUrl) {
  const m = typeof dataUrl === 'string' && dataUrl.match(/^data:([^;,]+);base64,([A-Za-z0-9+/=]+)$/);
  if (!m) return null;
  const mime = m[1].toLowerCase();
  const ext = ALLOWED_MIMES.get(mime);
  if (!ext) return null;
  const bin = atob(m[2]);
  if (bin.length > MAX_UPLOAD_BYTES) return { tooLarge: true };
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return { bytes, mime: mime === 'image/jpg' ? 'image/jpeg' : mime, ext };
}

export async function GET(req) {
  const admin = getSupabaseAdmin();
  if (!admin) return jsonResp({ ok: false, error: 'Storage not configured' }, 503);

  try {
    const auth = await authenticateEdgeRequest(req, admin, { allowGuest: false });
    if (!auth.ok) {
      return jsonResp({ ok: false, error: auth.error, accessDenied: Boolean(auth.accessDenied), code: auth.code || '' }, auth.status);
    }

    const url = new URL(req.url);
    const rawPath = String(url.searchParams.get('path') || '').trim();
    const match = rawPath.match(/^articles\/([A-Za-z0-9_-]{1,64})\.(webp|jpg|jpeg|png|gif)$/i);
    if (!match) {
      return jsonResp({ ok: false, error: 'Invalid attachment path' }, 400);
    }
    const cleanPath = `articles/${match[1]}.${match[2].toLowerCase()}`;
    const mime = EXT_TO_MIME[match[2].toLowerCase()] || 'application/octet-stream';

    const res = await fetch(`${admin.url}/storage/v1/object/attachments/${cleanPath}`, {
      headers: { apikey: admin.serviceKey, ...(admin.headers.Authorization ? { Authorization: admin.headers.Authorization } : {}) },
    });
    if (!res.ok) {
      return jsonResp({ ok: false, error: 'Attachment not found' }, res.status === 404 ? 404 : 502);
    }
    return new Response(res.body, {
      status: 200,
      headers: {
        'Content-Type': mime,
        'X-Content-Type-Options': 'nosniff',
        'Cache-Control': 'private, max-age=86400',
      },
    });
  } catch (err) {
    return safeServerError(err, 'upload/GET', 500);
  }
}

export async function POST(req) {
  const rl = checkRateLimit(clientIpKey(req, 'upload'), { limit: 40, windowMs: 60_000 });
  if (!rl.allowed) return jsonResp({ ok: false, error: 'Too many uploads. Try again shortly.' }, 429);

  const admin = getSupabaseAdmin();
  if (!admin) return jsonResp({ ok: false, error: 'Storage not configured' }, 503);

  try {
    const auth = await authenticateEdgeRequest(req, admin, { allowGuest: false });
    if (!auth.ok) {
      return jsonResp({ ok: false, error: auth.error, accessDenied: Boolean(auth.accessDenied), code: auth.code || '' }, auth.status);
    }
    if (!isEditorOrAbove(auth.caller.role)) {
      return jsonResp({ ok: false, error: 'Editors or Admins can upload workspace media' }, 403);
    }

    const ct = String(req.headers.get('content-type') || '').toLowerCase();
    let safeId = '';
    let bytes = null;
    let mime = '';
    let ext = '';

    if (ct.includes('multipart/form-data')) {
      const form = await req.formData();
      const file = form.get('file');
      safeId = String(form.get('id') || `img_${Date.now()}`).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 64);
      if (!file || typeof file.arrayBuffer !== 'function') {
        return jsonResp({ ok: false, error: 'Image file is required' }, 400);
      }
      mime = String(file.type || '').toLowerCase();
      ext = ALLOWED_MIMES.get(mime) || '';
      if (!ext) {
        return jsonResp({ ok: false, error: 'Unsupported image format (PNG, JPEG, WebP, GIF only)' }, 415);
      }
      if (Number(file.size || 0) > MAX_UPLOAD_BYTES) {
        return jsonResp({ ok: false, error: 'Image exceeds 5 MB limit' }, 413);
      }
      bytes = new Uint8Array(await file.arrayBuffer());
      mime = mime === 'image/jpg' ? 'image/jpeg' : mime;
    } else {
      const body = await req.json();
      safeId = String(body?.id || `img_${Date.now()}`).replace(/[^A-Za-z0-9_-]/g, '').slice(0, 64);
      const parsed = decodeDataUrlImage(body?.dataUrl);
      if (!parsed) {
        return jsonResp({ ok: false, error: 'Invalid or unsupported image data URL' }, 400);
      }
      if (parsed.tooLarge) {
        return jsonResp({ ok: false, error: 'Image exceeds 5 MB limit' }, 413);
      }
      bytes = parsed.bytes;
      mime = parsed.mime;
      ext = parsed.ext;
    }

    if (!safeId) safeId = `img_${Date.now()}`;
    const objectPath = `articles/${safeId}.${ext}`;
    const upRes = await fetch(`${admin.url}/storage/v1/object/attachments/${objectPath}`, {
      method: 'POST',
      headers: {
        apikey: admin.serviceKey,
        ...(admin.headers.Authorization ? { Authorization: admin.headers.Authorization } : {}),
        'Content-Type': mime,
        'Cache-Control': 'private, max-age=31536000',
        'x-upsert': 'true',
      },
      body: bytes,
    });
    if (!upRes.ok) {
      return jsonResp({ ok: false, error: 'Storage upload failed' }, 502);
    }
    return jsonResp({ ok: true, url: `/api/upload?path=${encodeURIComponent(objectPath)}` });
  } catch (err) {
    return safeServerError(err, 'upload/POST', 500);
  }
}
