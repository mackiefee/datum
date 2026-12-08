import { ls } from '../utils/storage.js';
import { escapeXml } from '../utils/sanitizeCore.js';
import { DEFAULT_ACCESS_POLICY, toPublicLoginPolicy } from './accessPolicy.js';

const SESSION_KEY = 'kb2-auth-session';
const LOCAL_SIGNOUT_KEY = 'kb2-local-signed-out';
const PKCE_VERIFIER_KEY = 'datum_pkce_verifier';
const OAUTH_RETURN_TO_KEY = 'datum-oauth-return-to-v1';
const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || '';
const SUPABASE_ANON = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || '';
const IS_DEV_AUTH =
  typeof process !== 'undefined' &&
  process.env?.NODE_ENV === 'development' &&
  process.env?.NEXT_PUBLIC_DEV_AUTH === 'true';

let inMemorySupaToken = '';

const SENSITIVE_STORAGE_KEYS = [
  'kb2-res',
  'kb2-tree',
  'kb2-users',
  'kb2-teams',
  'kb2-cols',
  'kb2-acts',
  'kb2-slogs',
  'kb2-flags',
  'kb2-shares',
  'kb2-team-acks',
  'kb2-ack',
  'kb2-req',
  'kb2-hist',
  'kb2-chk',
  'kb2-img',
  'kb2-pins',
  'kb2-fav',
  'kb2-seen',
  'kb2-news-meta-v1',
  'kb2-deleted-news-seeds',
  'datum-naming-custom-schemas-v1',
  'kb2-uid',
];
const SENSITIVE_STORAGE_PREFIXES = [
  'kb2-tasks:',
  'kb2-privnotes:',
  'kb2-privres:',
  'kb2-brain-state:',
  'kb2-chats',
  'datum_chats_v1',
  'datum_active_chat_v1',
  'datum_mob_chats_v1',
];

export const hasSupabaseAuth = Boolean(SUPABASE_URL);
export const defaultAllowedDomains = [...DEFAULT_ACCESS_POLICY.allowedDomains];

export function makeGooglePhotoFallback(name = 'User', color = '#0a84ff') {
  const init = escapeXml(
    String(name || 'U')
      .trim()
      .split(/\s+/)
      .map((w) => w[0])
      .join('')
      .slice(0, 2)
      .toUpperCase() || 'U'
  );
  const safeColor = /^#[0-9a-f]{3,8}$/i.test(String(color || '').trim()) ? String(color).trim() : '#0a84ff';
  return (
    'data:image/svg+xml,' +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${safeColor}"/><stop offset="1" stop-color="#5e5ce6"/></linearGradient></defs><rect width="80" height="80" rx="40" fill="url(#g)"/><text x="40" y="49" text-anchor="middle" fill="#fff" font-family="-apple-system,Inter,sans-serif" font-weight="700" font-size="26">${init}</text></svg>`
    )
  );
}

export function isLocalhostEnv() {
  return (
    typeof window !== 'undefined' &&
    (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
  );
}

export function purgeSensitiveLocalCache() {
  if (typeof window === 'undefined' || !window.localStorage) return;
  try {
    SENSITIVE_STORAGE_KEYS.forEach((k) => window.localStorage.removeItem(k));
    const allKeys = [];
    for (let i = 0; i < window.localStorage.length; i++) {
      const k = window.localStorage.key(i);
      if (k) allKeys.push(k);
    }
    allKeys.forEach((k) => {
      if (SENSITIVE_STORAGE_PREFIXES.some((pref) => k.startsWith(pref))) {
        window.localStorage.removeItem(k);
      }
    });
  } catch {}
}

export function loadStoredSession() {
  const s = ls.get(SESSION_KEY);
  if (s && s.claims) {
    if (s.token === 'local-fallback-token') {
      ls.set(SESSION_KEY, null);
      return null;
    }
    if (s.claims.exp && Date.now() > s.claims.exp) {
      ls.set(SESSION_KEY, null);
    } else if (s.authenticated || s.token) {
      return { claims: s.claims, authenticated: true };
    }
  }
  if (IS_DEV_AUTH && isLocalhostEnv()) {
    let signedOut = false;
    try {
      signedOut = sessionStorage.getItem(LOCAL_SIGNOUT_KEY) === '1';
    } catch {}
    if (signedOut) return null;

    const claims = {
      sub: 'local-dev-superadmin',
      email: 'dev@localhost.local',
      name: 'Local Developer',
      avatar: makeGooglePhotoFallback('Local Developer', '#0a84ff'),
      hd: 'localhost.local',
      provider: 'google',
      emailVerified: true,
      role: 'SuperAdmin',
      iat: Date.now(),
      exp: Date.now() + 1000 * 60 * 60 * 24 * 7,
    };
    const devSession = { authenticated: true, claims };
    saveStoredSession(devSession);
    return devSession;
  }
  return null;
}

export function saveStoredSession(session) {
  if (session && typeof window !== 'undefined') {
    try {
      sessionStorage.removeItem(LOCAL_SIGNOUT_KEY);
    } catch {}
  }
  if (!session) {
    ls.set(SESSION_KEY, null);
    return;
  }
  // Never store raw JWT or supaToken in localStorage (auth relies on HttpOnly datum_session cookie)
  ls.set(SESSION_KEY, { claims: session.claims, authenticated: true });
}

export function clearStoredSession() {
  inMemorySupaToken = '';
  ls.set(SESSION_KEY, null);
}

function toBase64UrlClient(bytes) {
  let bin = '';
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  for (let i = 0; i < arr.length; i++) bin += String.fromCharCode(arr[i]);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

export function consumePostAuthReturnUrl() {
  if (typeof window === 'undefined') return '';
  try {
    const raw = sessionStorage.getItem(OAUTH_RETURN_TO_KEY) || '';
    sessionStorage.removeItem(OAUTH_RETURN_TO_KEY);
    if (raw && raw.startsWith('/') && !raw.startsWith('//')) return raw;
  } catch {}
  return '';
}

export async function startSupabaseGoogleOAuth(overrideSupabaseUrl = '') {
  if (typeof window === 'undefined') {
    return { redirected: false, reason: 'not_configured' };
  }
  let targetUrl = String(overrideSupabaseUrl || SUPABASE_URL || '').trim().replace(/\/+$/, '');
  if (!targetUrl) {
    try {
      const p = await fetchPublicLoginPolicy();
      targetUrl = String(p?.oauthUrl || '').trim().replace(/\/+$/, '');
    } catch {}
  }
  if (!targetUrl || !/^https?:\/\//i.test(targetUrl)) {
    return { redirected: false, reason: 'not_configured' };
  }
  try {
    sessionStorage.removeItem(LOCAL_SIGNOUT_KEY);
    const keepParams = new URLSearchParams(window.location.search || '');
    ['code', 'error', 'error_description', 'error_code'].forEach((k) => keepParams.delete(k));
    const keepQs = keepParams.toString();
    const rawHash = window.location.hash || '';
    const keepHash = /access_token=|error=/.test(rawHash) ? '' : rawHash;
    if (keepQs || keepHash || window.location.pathname !== '/') {
      sessionStorage.setItem(OAUTH_RETURN_TO_KEY, window.location.pathname + (keepQs ? '?' + keepQs : '') + keepHash);
    } else {
      sessionStorage.removeItem(OAUTH_RETURN_TO_KEY);
    }
  } catch {}

  const verifierBytes = new Uint8Array(32);
  crypto.getRandomValues(verifierBytes);
  const verifier = toBase64UrlClient(verifierBytes);
  try {
    sessionStorage.setItem(PKCE_VERIFIER_KEY, verifier);
  } catch {}

  let challengeParam = '';
  try {
    if (crypto?.subtle?.digest) {
      const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
      const challenge = toBase64UrlClient(new Uint8Array(hash));
      challengeParam = `&code_challenge=${encodeURIComponent(challenge)}&code_challenge_method=s256`;
    }
  } catch {}

  const redirectTo = encodeURIComponent(window.location.origin + window.location.pathname);
  const url = `${targetUrl}/auth/v1/authorize?provider=google&redirect_to=${redirectTo}${challengeParam}&access_type=offline&prompt=select_account`;
  window.location.assign(url);
  return { redirected: true };
}

export async function fetchPublicLoginPolicy() {
  try {
    const res = await fetch('/api/edge/auth?action=login_policy', {
      method: 'GET',
      credentials: 'same-origin',
      cache: 'no-store',
    });
    const out = await res.json().catch(() => null);
    if (res.ok && out && out.policy) {
      return out.policy;
    }
  } catch {}
  return {
    ...toPublicLoginPolicy(DEFAULT_ACCESS_POLICY),
    isLocalDev: IS_DEV_AUTH && isLocalhostEnv(),
  };
}

let inflightOAuthPromise = null;

export function formatLoginError(rawError = '', code = '') {
  const raw = String(rawError || '').trim();
  const c = String(code || '').trim().toUpperCase();

  if (c === 'ACCOUNT_DEACTIVATED' || /deactivated/i.test(raw)) {
    return {
      title: 'Account Deactivated',
      message: 'Your Datum workspace account has been deactivated. Contact your administrator to restore access.',
      kind: 'deactivated',
    };
  }

  if (/access_denied|cancelled|canceled/i.test(raw) && !/explicitly|not on the|policy|whitelist|domain|blocked/i.test(raw)) {
    return {
      title: 'Sign-in Cancelled',
      message: 'Google sign-in was cancelled before completion. You can try again whenever you’re ready.',
      kind: 'neutral',
    };
  }

  if (c === 'SESSION_REVOKED' || /session revoked|no longer authorized|expired|session has ended/i.test(raw)) {
    return {
      title: 'Session Ended',
      message: 'Your workspace session has ended or your access permissions were updated. Please sign in again.',
      kind: 'neutral',
    };
  }

  if (
    ['NOT_WHITELISTED', 'DOMAIN_NOT_ALLOWED', 'DIRECTORY_REQUIRED', 'EMAIL_BLOCKED', 'OAUTH_DENIED', 'GUEST_DISABLED', 'UNEXPECTED_FAILURE', 'SERVER_ERROR'].includes(c) ||
    /database error saving new user|unexpected_failure|server_error|not on the approved|not in allowed|must be invited|whitelist|strict policy blocked|explicitly blocked|access denied|403|unauthorized|isn['’]?t authorized|not authorized|access restricted|approved workspace email/i.test(raw)
  ) {
    return {
      title: 'Access Restricted',
      message: 'This Google account isn’t authorized to access Datum. Please sign in with an approved workspace email or ask your administrator for an invitation.',
      kind: 'restricted',
    };
  }

  return {
    title: 'Unable to Sign In',
    message: raw || 'We couldn’t complete sign-in right now. Please try again.',
    kind: 'restricted',
  };
}

export async function consumeSupabaseOAuthHash() {
  if (typeof window === 'undefined') return null;
  if (inflightOAuthPromise) return inflightOAuthPromise;

  const hashStr = window.location.hash ? window.location.hash.slice(1) : '';
  const searchStr = window.location.search ? window.location.search.slice(1) : '';
  const hashParams = new URLSearchParams(hashStr);
  const searchParams = new URLSearchParams(searchStr);

  const oauthErr =
    hashParams.get('error_description') ||
    searchParams.get('error_description') ||
    hashParams.get('error') ||
    searchParams.get('error');
  const errCode =
    hashParams.get('error_code') ||
    searchParams.get('error_code') ||
    hashParams.get('error') ||
    searchParams.get('error') ||
    '';
  const authCode = searchParams.get('code');
  const accessToken = hashParams.get('access_token');
  if (!oauthErr && !authCode && !accessToken) return null;

  inflightOAuthPromise = (async () => {
    if (oauthErr) {
      ['error', 'error_description', 'error_code', 'code'].forEach((k) => searchParams.delete(k));
      const cleanQs = searchParams.toString();
      const safeHash = /access_token=|error=/.test(window.location.hash || '') ? '' : window.location.hash || '';
      window.history.replaceState(null, '', window.location.pathname + (cleanQs ? '?' + cleanQs : '') + safeHash);
      clearStoredSession();
      purgeSensitiveLocalCache();
      const decoded = decodeURIComponent(oauthErr.replace(/\+/g, ' '));
      const formatted = formatLoginError(decoded, errCode);
      return {
        ok: false,
        accessDenied: true,
        code: 'OAUTH_DENIED',
        error: formatted.message,
        errorTitle: formatted.title,
      };
    }

    if (authCode) {
      let verifier = '';
      try {
        verifier = sessionStorage.getItem(PKCE_VERIFIER_KEY) || '';
        sessionStorage.removeItem(PKCE_VERIFIER_KEY);
      } catch {}
      searchParams.delete('code');
      const remainingSearch = searchParams.toString();
      window.history.replaceState(
        null,
        '',
        window.location.pathname + (remainingSearch ? '?' + remainingSearch : '') + (window.location.hash || '')
      );
      try {
        const res = await fetch('/api/edge/auth', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'same-origin',
          cache: 'no-store',
          body: JSON.stringify({ action: 'exchange_supabase_code', code: authCode, codeVerifier: verifier }),
        });
        const out = await res.json().catch(() => ({}));
        if (res.ok && out.ok && out.claims) {
          const returnTo = consumePostAuthReturnUrl();
          if (returnTo && !window.location.search) {
            window.history.replaceState(null, '', returnTo);
          }
          const session = { authenticated: true, claims: out.claims };
          saveStoredSession(session);
          return { ok: true, session, aiMode: out.aiMode || 'standard', policy: out.policy || null };
        }
        clearStoredSession();
        purgeSensitiveLocalCache();
        const formatted = formatLoginError(out?.error || 'Sign-in rejected by workspace whitelist policy.', out?.code);
        return {
          ok: false,
          accessDenied: true,
          code: out?.code || 'OAUTH_DENIED',
          error: formatted.message,
          errorTitle: formatted.title,
        };
      } catch {
        clearStoredSession();
        purgeSensitiveLocalCache();
        return {
          ok: false,
          accessDenied: true,
          error: 'Unable to exchange Google OAuth authorization code with workspace server.',
        };
      }
    }

    window.history.replaceState(null, '', window.location.pathname + window.location.search);

    try {
      const res = await fetch('/api/edge/auth', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        cache: 'no-store',
        body: JSON.stringify({ action: 'verify_supabase_token', token: accessToken }),
      });
      const out = await res.json().catch(() => ({}));
      if (res.ok && out.ok && out.claims) {
        const returnTo = consumePostAuthReturnUrl();
        if (returnTo && !window.location.search) {
          window.history.replaceState(null, '', returnTo);
        }
        inMemorySupaToken = accessToken || '';
        const session = { authenticated: true, claims: out.claims };
        saveStoredSession(session);
        return { ok: true, session, aiMode: out.aiMode || 'standard', policy: out.policy || null };
      }
      clearStoredSession();
      purgeSensitiveLocalCache();
      const formatted = formatLoginError(out?.error || 'Sign-in rejected by workspace whitelist policy.', out?.code);
      return {
        ok: false,
        accessDenied: true,
        code: out?.code || 'OAUTH_DENIED',
        error: formatted.message,
        errorTitle: formatted.title,
      };
    } catch {
      clearStoredSession();
      purgeSensitiveLocalCache();
      return {
        ok: false,
        accessDenied: true,
        error: 'Unable to verify Google OAuth session with workspace server.',
      };
    }
  })();

  return inflightOAuthPromise;
}

export async function issueVerifiedSession(profile, { idToken } = {}) {
  try {
    const res = await fetch('/api/edge/auth', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      cache: 'no-store',
      body: JSON.stringify({
        action: 'issue',
        profile,
        ...(idToken ? { idToken } : {}),
      }),
    });
    const out = await res.json().catch(() => ({}));
    if (!res.ok || !out.ok || !out.claims) {
      return {
        ok: false,
        accessDenied: Boolean(out?.accessDenied || res.status === 403),
        code: out?.code || '',
        error: out?.error || 'Authentication denied by server policy',
      };
    }
    const nextSession = { authenticated: true, claims: out.claims };
    saveStoredSession(nextSession);
    return { ok: true, session: nextSession, aiMode: out.aiMode || 'standard', policy: out.policy || null };
  } catch {
    return {
      ok: false,
      accessDenied: true,
      error: 'Unable to reach workspace authentication server.',
    };
  }
}

export async function verifyStoredSessionWithServer(session) {
  if (!session || !session.claims) return { ok: false, reason: 'No active session' };
  if (IS_DEV_AUTH && isLocalhostEnv() && session.claims.sub === 'local-dev-superadmin') {
    return issueVerifiedSession({
      email: session.claims.email,
      name: session.claims.name,
      googleSub: session.claims.sub,
      provider: 'google',
      emailVerified: true,
    });
  }
  try {
    const res = await fetch('/api/edge/auth', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      cache: 'no-store',
      body: JSON.stringify({ action: 'verify' }),
    });
    const out = await res.json().catch(() => ({}));
    if (!res.ok || !out.valid) {
      return {
        ok: false,
        accessDenied: Boolean(out?.accessDenied || res.status === 403 || res.status === 401),
        code: out?.code || '',
        error: out?.reason || out?.error || 'Session is no longer authorized.',
      };
    }
    const updatedSession = {
      authenticated: true,
      claims: out.claims || session.claims,
    };
    saveStoredSession(updatedSession);
    return { ok: true, session: updatedSession, aiMode: out.aiMode || 'standard', policy: out.policy || null };
  } catch {
    // Fail closed when authentication server cannot verify the session
    return {
      ok: false,
      offline: true,
      accessDenied: true,
      error: 'Unable to verify session with workspace server.',
    };
  }
}

export async function signOutAuth({ markLocalSignOut = true } = {}) {
  inflightOAuthPromise = null;
  if (markLocalSignOut && typeof window !== 'undefined') {
    try {
      sessionStorage.setItem(LOCAL_SIGNOUT_KEY, '1');
    } catch {}
  }
  const supaTok = inMemorySupaToken;
  clearStoredSession();
  purgeSensitiveLocalCache();
  try {
    await fetch('/api/edge/auth', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      cache: 'no-store',
      body: JSON.stringify({ action: 'logout' }),
    });
  } catch {}
  if (SUPABASE_URL && SUPABASE_ANON && supaTok) {
    try {
      await fetch(`${SUPABASE_URL}/auth/v1/logout`, {
        method: 'POST',
        headers: { apikey: SUPABASE_ANON, Authorization: `Bearer ${supaTok}` },
      });
    } catch {}
  }
}
