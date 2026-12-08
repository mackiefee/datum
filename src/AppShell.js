'use client';

import dynamic from 'next/dynamic';
import { Fragment, html, useEffect, useState } from './lib/react.js';
import {
  consumeSupabaseOAuthHash,
  formatLoginError,
  loadStoredSession,
  purgeSensitiveLocalCache,
  signOutAuth,
  startSupabaseGoogleOAuth,
  verifyStoredSessionWithServer,
} from './lib/auth.js';
import { normalizeAccessPolicy } from './lib/accessPolicy.js';
import { parseRevitLinkUrl } from './utils/revitLink.js';
import { DatumMark, Ic } from './components/Icon.js';
import { LoginView } from './components/LoginView.js';

const WorkspaceApp = dynamic(
  () => import('./App.js').then((m) => m.App),
  {
    ssr: false,
    loading: () => html`<main
      className="app-boot-shell"
      aria-busy="true"
      style=${{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        background: 'var(--bg, #f5f5f7)',
        color: 'var(--sub, #6e6e73)',
        fontFamily: 'var(--font-inter), Inter, system-ui, sans-serif',
        fontSize: '14px',
      }}
    >
      Loading Datum…
    </main>`,
  }
);

const RevitLinkModal = dynamic(
  () => import('./components/RevitLinkModal.js').then((m) => m.RevitLinkModal),
  { ssr: false }
);

export function AppShell() {
  const [authSession, setAuthSession] = useState(() => loadStoredSession());
  const [shellPolicy, setShellPolicy] = useState(null);
  const [freshSignIn, setFreshSignIn] = useState(false);
  const [loginError, setLoginError] = useState('');
  const [pendingRevitAuthCb, setPendingRevitAuthCb] = useState(null);
  const [revitLinkCtx, setRevitLinkCtx] = useState(null);

  useEffect(() => {
    let alive = true;
    const revokeToLogin = (reason, code = '') => {
      signOutAuth({ markLocalSignOut: true }).catch(() => {});
      purgeSensitiveLocalCache();
      setFreshSignIn(false);
      setAuthSession(null);
      const formatted = formatLoginError(reason, code);
      setLoginError(formatted.message);
    };

    const onRevokedEvent = (ev) => {
      if (!alive || authSession) return;
      const msg = (ev && ev.detail && (ev.detail.error || ev.detail.reason)) || 'Your access has been revoked by SuperAdmin.';
      revokeToLogin(msg, (ev && ev.detail && ev.detail.code) || '');
    };
    if (typeof window !== 'undefined') {
      window.addEventListener('datum:access-revoked', onRevokedEvent);
    }

    consumeSupabaseOAuthHash().then((out) => {
      if (!alive) return;
      if (out && out.ok && out.session) {
        setLoginError('');
        if (out.policy) setShellPolicy(normalizeAccessPolicy(out.policy));
        setFreshSignIn(true);
        setAuthSession(out.session);
      } else if (out && out.error) {
        revokeToLogin(out.error, out.code || '');
      } else {
        const stored = loadStoredSession();
        if (stored) {
          verifyStoredSessionWithServer(stored).then((ver) => {
            if (!alive) return;
            if (ver && ver.ok && ver.session) {
              if (ver.policy) setShellPolicy(normalizeAccessPolicy(ver.policy));
              setAuthSession(ver.session);
            } else if (ver && !ver.ok) {
              revokeToLogin(ver.error || ver.reason || 'Session revoked or blocked by whitelist policy.');
            }
          });
        }
      }
    });

    return () => {
      alive = false;
      if (typeof window !== 'undefined') {
        window.removeEventListener('datum:access-revoked', onRevokedEvent);
      }
    };
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined' || authSession) return;
    try {
      const sp = new URLSearchParams(window.location.search || '');
      const qCb = sp.get('revit_auth_cb') || '';
      if (qCb && /^http:\/\/(127\.0\.0\.1|localhost):\d+\/cb$/i.test(qCb)) {
        window.sessionStorage.setItem('datum-revit-auth-cb', qCb);
        window.sessionStorage.removeItem('datum-revit-oauth-started');
        sp.delete('revit_auth_cb');
        const cleanQs = sp.toString();
        window.history.replaceState(
          null,
          '',
          window.location.pathname + (cleanQs ? '?' + cleanQs : '') + (window.location.hash || '')
        );
      }
      const cbUrl = window.sessionStorage.getItem('datum-revit-auth-cb');
      setPendingRevitAuthCb(cbUrl && /^http:\/\/(127\.0\.0\.1|localhost):\d+\/cb$/i.test(cbUrl) ? cbUrl : null);
    } catch {}
  }, [authSession]);

  useEffect(() => {
    if (typeof window === 'undefined' || authSession) return;
    const syncRevitLink = () => {
      const parsed = parseRevitLinkUrl(window.location.search, window.location.hash);
      if (parsed) {
        setRevitLinkCtx(parsed);
        return true;
      }
      return false;
    };
    syncRevitLink();
    const onRevitLoc = () => {
      if (!syncRevitLink() && window.location.pathname !== '/open') setRevitLinkCtx(null);
    };
    window.addEventListener('hashchange', onRevitLoc);
    window.addEventListener('popstate', onRevitLoc);
    return () => {
      window.removeEventListener('hashchange', onRevitLoc);
      window.removeEventListener('popstate', onRevitLoc);
    };
  }, [authSession]);

  if (authSession) {
    return html`<${WorkspaceApp}
      initialSession=${authSession}
      initialPolicy=${shellPolicy}
      freshSignIn=${freshSignIn}
      onSessionRevoked=${(reason = '') => {
        setFreshSignIn(false);
        setAuthSession(null);
        setShellPolicy(null);
        if (reason) setLoginError(reason);
      }}
    />`;
  }

  const cancelRevitAuth = () => {
    try {
      window.sessionStorage.removeItem('datum-revit-auth-cb');
      window.sessionStorage.removeItem('datum-revit-oauth-started');
    } catch {}
    setPendingRevitAuthCb(null);
  };

  return html`<${Fragment}>
    <${LoginView}
      initialError=${loginError}
      onSignedIn=${(session) => {
        setLoginError('');
        setFreshSignIn(true);
        setAuthSession(session);
      }}
    />
    ${pendingRevitAuthCb &&
    html`<div
      className="ov rvt-lk-ov"
      role="dialog"
      aria-modal="true"
      aria-label="Authorize Datum Revit Plugin"
      onClick=${cancelRevitAuth}
    >
      <div className="rvt-lk-card" onClick=${(e) => e.stopPropagation()}>
        <button type="button" className="x" onClick=${cancelRevitAuth} aria-label="Close">
          <${Ic} n="x" s=${15} />
        </button>
        <div className="rvt-lk-top">
          <${DatumMark} s=${30} />
          <div className="rvt-lk-badges">
            <span className="pill" style=${{ '--c': '#0a84ff' }}>Autodesk Revit Plugin</span>
          </div>
        </div>
        <h2 className="rvt-lk-title">Authorize Datum Revit Plugin?</h2>
        <p style=${{ margin: '8px 0 0', color: 'var(--sub)', fontSize: 13.5, lineHeight: 1.5 }}>
          Sign in to Datum first or continue with Google to authorize the local Revit plugin connection.
        </p>
        <div className="insp-group" style=${{ marginTop: 14 }}>
          <div className="insp-row">
            <span className="insp-k">Plugin Connection<small>Local Revit plugin listener</small></span>
            <span className="insp-v"><code className="rvt-lk-uid">${pendingRevitAuthCb}</code></span>
          </div>
        </div>
        <div style=${{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 18 }}>
          <button type="button" className="btn" onClick=${cancelRevitAuth}>Cancel</button>
          <button
            type="button"
            className="btn p"
            onClick=${async () => {
              try {
                window.sessionStorage.setItem('datum-revit-oauth-started', '1');
              } catch {}
              try {
                const out = await startSupabaseGoogleOAuth((shellPolicy && shellPolicy.oauthUrl) || '');
                if (out && out.redirected) return;
              } catch {}
              setLoginError('Google OAuth is not configured on this deployment (missing NEXT_PUBLIC_SUPABASE_URL).');
            }}
          >
            Continue with Google
          </button>
        </div>
      </div>
    </div>`}
    ${revitLinkCtx &&
    html`<${RevitLinkModal}
      linkCtx=${revitLinkCtx}
      res=${[]}
      onClose=${() => {
        setRevitLinkCtx(null);
        if (typeof window !== 'undefined' && (window.location.pathname === '/open' || window.location.hash)) {
          try {
            window.history.replaceState({}, '', '/');
          } catch {}
        }
      }}
    />`}
  </${Fragment}>`;
}
