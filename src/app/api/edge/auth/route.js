import {
  DEFAULT_ACCESS_POLICY,
  SESSION_COOKIE,
  authenticateEdgeRequest,
  buildClearSessionCookie,
  buildSessionCookie,
  evaluateAccessPolicy,
  exchangeSupabasePkceCode,
  fetchServerAccessPolicy,
  getSupabaseAdmin,
  isAdminRole,
  isStrictLocalhostDev,
  lookupDbUser,
  mapDbRole,
  normalizeAccessPolicy,
  parseCookie,
  revokeUnauthorizedAutoProvision,
  safeServerError,
  saveServerAccessPolicy,
  signHmacJwt,
  toPublicLoginPolicy,
  verifyGoogleIdToken,
  verifyHmacJwt,
  verifySupabaseOAuthJwt,
  writeAuthAuditLog,
} from '../../../../lib/edgeAuth.js';
import { getUserAiMode, normalizeEmail } from '../../../../lib/accessPolicy.js';
import { checkRateLimit, clientIpKey } from '../../../../lib/rateLimit.js';

export const runtime = 'edge';

function jsonResp(data, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json',
      'Cache-Control': 'no-store',
      ...extraHeaders,
    },
  });
}

async function finishOAuthSignIn({ admin, profile, policy, source, req }) {
  const dbUser = await lookupDbUser(admin, profile.email);
  const verdict = evaluateAccessPolicy({
    email: profile.email,
    isGuest: false,
    dbUser,
    policy,
  });

  if (!verdict.allowed) {
    if (dbUser) {
      await revokeUnauthorizedAutoProvision(admin, dbUser, policy);
    }
    await writeAuthAuditLog(admin, {
      email: profile.email,
      provider: 'google',
      event_type: verdict.code === 'ACCOUNT_DEACTIVATED' ? 'login_blocked_deactivated' : 'login_blocked_whitelist',
      hosted_domain: profile.hd,
      metadata: { google_sub: profile.sub, code: verdict.code, reason: verdict.reason, source },
    });
    return jsonResp(
      {
        ok: false,
        accessDenied: true,
        code: verdict.code,
        error: verdict.reason,
      },
      403,
      { 'Set-Cookie': buildClearSessionCookie(req) }
    );
  }

  const claims = {
    sub: profile.sub,
    email: profile.email,
    name: (dbUser && dbUser.name) || profile.name,
    avatar: profile.avatar || '',
    hd: profile.hd || profile.email.split('@')[1] || '',
    provider: 'google',
    emailVerified: true,
    role: mapDbRole(verdict.effectiveRole || (dbUser && dbUser.role), 'Member'),
    scope: 'web',
    sv: (dbUser && dbUser.session_version) || 1,
    iat: Date.now(),
    exp: Date.now() + 1000 * 60 * 60 * 24 * 7,
  };
  const signedToken = await signHmacJwt(claims);
  await writeAuthAuditLog(admin, {
    email: profile.email,
    user_id: dbUser ? dbUser.id : null,
    provider: 'google',
    event_type: 'login_success',
    hosted_domain: claims.hd,
    metadata: { google_sub: claims.sub, source, matched_rule: verdict.matchedRule },
  });
  return jsonResp(
    {
      ok: true,
      claims,
      aiMode: getUserAiMode(policy, profile.email),
      policy: toPublicLoginPolicy(policy),
    },
    200,
    { 'Set-Cookie': buildSessionCookie(signedToken, 7 * 86400, req) }
  );
}

export async function GET(req) {
  const admin = getSupabaseAdmin();
  const policy = await fetchServerAccessPolicy(admin, { force: true });
  const oauthUrl = String(
    (admin && admin.url) || process.env.NEXT_PUBLIC_SUPABASE_URL || process.env.SUPABASE_URL || ''
  )
    .trim()
    .replace(/\/+$/, '');
  return jsonResp({
    ok: true,
    policy: {
      ...toPublicLoginPolicy(policy),
      isLocalDev: isStrictLocalhostDev(req),
      oauthUrl,
    },
  });
}

export async function POST(req) {
  const rl = checkRateLimit(clientIpKey(req, 'edge-auth'), { limit: 30, windowMs: 60_000 });
  if (!rl.allowed) {
    return jsonResp({ ok: false, error: 'Too many authentication requests. Try again shortly.' }, 429);
  }

  try {
    const body = await req.json();
    const { action = 'issue', profile, token, idToken, code, codeVerifier } = body || {};
    const admin = getSupabaseAdmin();

    if (action === 'logout') {
      return jsonResp({ ok: true }, 200, { 'Set-Cookie': buildClearSessionCookie(req) });
    }

    if (action === 'verify') {
      const candidateToken = token || parseCookie(req, SESSION_COOKIE);
      const checked = await verifyHmacJwt(candidateToken);
      if (!checked.valid || !checked.claims) {
        return jsonResp(
          { valid: false, reason: checked.reason || 'Invalid token' },
          401,
          { 'Set-Cookie': buildClearSessionCookie(req) }
        );
      }
      if (checked.claims.scope === 'revit_lookup_only' || checked.claims.scope === 'revit_plugin') {
        return jsonResp(
          { valid: false, accessDenied: true, code: 'SCOPE_FORBIDDEN', reason: 'Revit plugin token cannot access web session' },
          403
        );
      }
      const policy = await fetchServerAccessPolicy(admin, { force: true });
      const email = normalizeEmail(checked.claims.email || '');
      const isGuest = checked.claims.provider === 'guest' || checked.claims.role === 'Guest' || checked.claims.role === 'guest';
      const dbUser = !isGuest && email ? await lookupDbUser(admin, email) : null;

      if (dbUser && checked.claims.sv && Number(dbUser.session_version || 1) > Number(checked.claims.sv)) {
        return jsonResp(
          { valid: false, accessDenied: true, code: 'SESSION_REVOKED', reason: 'Session revoked' },
          401,
          { 'Set-Cookie': buildClearSessionCookie(req) }
        );
      }

      const verdict = evaluateAccessPolicy({ email, isGuest, dbUser, policy });
      if (!verdict.allowed) {
        if (dbUser) {
          await revokeUnauthorizedAutoProvision(admin, dbUser, policy);
        }
        return jsonResp(
          { valid: false, accessDenied: true, code: verdict.code, reason: verdict.reason },
          403,
          { 'Set-Cookie': buildClearSessionCookie(req) }
        );
      }

      return jsonResp({
        valid: true,
        claims: {
          ...checked.claims,
          role: mapDbRole(verdict.effectiveRole || (dbUser && dbUser.role), checked.claims.role || (isGuest ? 'Guest' : 'Member')),
        },
        aiMode: isGuest ? 'standard' : getUserAiMode(policy, email),
        policy: {
          ...toPublicLoginPolicy(policy),
          isLocalDev: isStrictLocalhostDev(req),
        },
      });
    }

    if (action === 'exchange_supabase_code') {
      if (!code || !codeVerifier) {
        return jsonResp({ ok: false, error: 'PKCE authorization code and verifier are required' }, 400);
      }
      const exchanged = await exchangeSupabasePkceCode(admin, code, codeVerifier);
      if (!exchanged || !exchanged.profile) {
        return jsonResp({ ok: false, error: 'Failed to exchange Google OAuth authorization code' }, 401);
      }
      const policy = await fetchServerAccessPolicy(admin, { force: true });
      return finishOAuthSignIn({ admin, profile: exchanged.profile, policy, source: 'oauth_pkce', req });
    }

    if (action === 'verify_supabase_token') {
      if (!token) {
        return jsonResp({ ok: false, error: 'Sign-in token is required' }, 400);
      }
      const supaProfile = await verifySupabaseOAuthJwt(admin, token);
      if (!supaProfile) {
        return jsonResp({ ok: false, error: 'Invalid or expired sign-in token' }, 401);
      }
      const policy = await fetchServerAccessPolicy(admin, { force: true });
      return finishOAuthSignIn({ admin, profile: supaProfile, policy, source: 'oauth', req });
    }

    if (action === 'get_policy') {
      const auth = await authenticateEdgeRequest(req, admin, { forcePolicyRefresh: true });
      if (!auth.ok) {
        return jsonResp({ ok: false, error: auth.error, accessDenied: auth.accessDenied, code: auth.code }, auth.status);
      }
      if (!isAdminRole(auth.caller.role)) {
        return jsonResp({ ok: false, error: 'Administrator privileges required to inspect full access policy' }, 403);
      }
      return jsonResp({ ok: true, policy: auth.policy });
    }

    if (action === 'save_policy') {
      const auth = await authenticateEdgeRequest(req, admin, { forcePolicyRefresh: true });
      if (!auth.ok) {
        return jsonResp({ ok: false, error: auth.error, accessDenied: auth.accessDenied, code: auth.code }, auth.status);
      }
      if (auth.caller.role !== 'super_admin') {
        return jsonResp({ ok: false, error: 'Only SuperAdmin can modify workspace whitelist & access policy' }, 403);
      }
      const saved = await saveServerAccessPolicy(admin, body.policy || {}, auth.caller.email);
      await writeAuthAuditLog(admin, {
        email: auth.caller.email,
        user_id: auth.caller.id,
        provider: 'google',
        event_type: 'access_policy_updated',
        metadata: {
          enabled: saved.enabled,
          mode: saved.mode,
          allowedDomains: saved.allowedDomains,
          allowedEmailsCount: saved.allowedEmails.length,
          blockedEmailsCount: saved.blockedEmails.length,
          allowGuestPortal: saved.allowGuestPortal,
          autoApproveDomainUsers: saved.autoApproveDomainUsers,
        },
      });
      return jsonResp({ ok: true, policy: saved });
    }

    if (action === 'simulate_access') {
      const auth = await authenticateEdgeRequest(req, admin, { forcePolicyRefresh: true });
      if (!auth.ok) {
        return jsonResp({ ok: false, error: auth.error, accessDenied: auth.accessDenied, code: auth.code }, auth.status);
      }
      if (!isAdminRole(auth.caller.role)) {
        return jsonResp({ ok: false, error: 'Administrator privileges required' }, 403);
      }
      const targetEmail = normalizeEmail(body.email || '');
      const targetIsGuest = Boolean(body.isGuest);
      const dbUser = !targetIsGuest && targetEmail ? await lookupDbUser(admin, targetEmail) : null;
      const draftPolicy = body.policy ? normalizeAccessPolicy(body.policy) : auth.policy || DEFAULT_ACCESS_POLICY;
      const verdict = evaluateAccessPolicy({
        email: targetEmail,
        isGuest: targetIsGuest,
        dbUser,
        policy: draftPolicy,
      });
      return jsonResp({ ok: true, verdict, inDirectory: Boolean(dbUser), directoryStatus: dbUser ? dbUser.status : null });
    }

    // action === 'issue': Session issuance from Google ID token, Guest (if enabled), or strict localhost dev
    const isGuest = profile && profile.provider === 'guest';
    const policy = await fetchServerAccessPolicy(admin, { force: true });

    if (isGuest) {
      const email = normalizeEmail(profile?.email || 'partner@client.example') || 'partner@client.example';
      const verdict = evaluateAccessPolicy({ email, isGuest: true, dbUser: null, policy });
      if (!verdict.allowed) {
        return jsonResp({ ok: false, accessDenied: true, code: verdict.code, error: verdict.reason }, 403);
      }
      const claims = {
        sub: profile.googleSub || `guest-${Date.now()}`,
        email,
        name: String(profile.name || 'External Partner').trim(),
        avatar: profile.avatar || '',
        hd: email.split('@')[1] || '',
        provider: 'guest',
        emailVerified: false,
        role: 'Guest',
        scope: 'web',
        sv: 1,
        iat: Date.now(),
        exp: Date.now() + 1000 * 60 * 60 * 12,
      };
      const signedToken = await signHmacJwt(claims);
      return jsonResp(
        { ok: true, claims, aiMode: 'standard', policy: toPublicLoginPolicy(policy) },
        200,
        { 'Set-Cookie': buildSessionCookie(signedToken, 12 * 3600, req) }
      );
    }

    let verifiedProfile = null;
    if (idToken) {
      verifiedProfile = await verifyGoogleIdToken(idToken);
      if (!verifiedProfile) {
        return jsonResp({ ok: false, accessDenied: true, code: 'INVALID_GOOGLE_TOKEN', error: 'Google ID token verification failed' }, 401);
      }
    } else if (isStrictLocalhostDev(req)) {
      if (!profile || !profile.email) {
        return jsonResp({ ok: false, error: 'Email is required' }, 400);
      }
      const cleanLocalEmail = normalizeEmail(profile.email);
      if (!cleanLocalEmail) {
        return jsonResp({ ok: false, error: 'Valid email is required' }, 400);
      }
      verifiedProfile = {
        sub: profile.googleSub || `local-${Date.now()}`,
        email: cleanLocalEmail,
        name: String(profile.name || cleanLocalEmail.split('@')[0]).trim(),
        avatar: profile.avatar || '',
        hd: cleanLocalEmail.split('@')[1] || '',
        emailVerified: profile.emailVerified !== false,
      };
    } else {
      return jsonResp(
        {
          ok: false,
          accessDenied: true,
          code: 'OAUTH_REQUIRED',
          error: 'Direct profile login is disabled in production. Sign in via Google OAuth.',
        },
        403
      );
    }

    if (verifiedProfile.emailVerified === false) {
      return jsonResp({ ok: false, accessDenied: true, code: 'UNVERIFIED_EMAIL', error: 'Security block: Google account email must be verified.' }, 403);
    }

    return finishOAuthSignIn({ admin, profile: verifiedProfile, policy, source: 'edge_session', req });
  } catch (err) {
    return safeServerError(err, 'edge/auth', 500);
  }
}
