import {
  authenticateEdgeRequest,
  buildTreeCatMap,
  canServerViewItem,
  fetchServerAccessPolicy,
  getSupabaseAdmin,
  isAdminRole,
  isEditorOrAbove,
  safeServerError,
  saveServerAccessPolicy,
  toPublicLoginPolicy,
  writeAuthAuditLog,
} from '../../../lib/edgeAuth.js';
import { normalizeAiMode, normalizeEmail } from '../../../lib/accessPolicy.js';
import { safeUrl, stripUnsafeHtml } from '../../../utils/sanitizeCore.js';
import { GUIDE, SEED } from '../../../data/seed.js';
import { TREE } from '../../../data/spaces.js';

export const runtime = 'edge';

const SHARED_RES_TYPES = new Set(['script', 'link', 'service', 'template', 'media']);
const VALID_VIS = new Set(['Public', 'Internal', 'Restricted']);

function jsonResp(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json',
      'Cache-Control': 'no-store',
    },
  });
}

async function resolveCallerTeams(admin, caller, dbUser) {
  if (!admin || !caller?.id || isAdminRole(caller.role)) return [];
  try {
    const [tmRes, teamsRes] = await Promise.all([
      fetch(`${admin.url}/rest/v1/team_members?user_id=eq.${encodeURIComponent(caller.id)}&select=team_id`, {
        headers: admin.headers,
        cache: 'no-store',
      }),
      fetch(`${admin.url}/rest/v1/teams?select=id,name`, {
        headers: admin.headers,
        cache: 'no-store',
      }),
    ]);
    const tmRows = tmRes.ok ? await tmRes.json() : [];
    const teamRows = teamsRes.ok ? await teamsRes.json() : [];
    const nameById = new Map((Array.isArray(teamRows) ? teamRows : []).map((t) => [t.id, t.name]));
    const out = [];
    if (dbUser && dbUser.primary_team_id && nameById.has(dbUser.primary_team_id)) {
      out.push(nameById.get(dbUser.primary_team_id));
    }
    (Array.isArray(tmRows) ? tmRows : []).forEach((m) => {
      const nm = nameById.get(m.team_id);
      if (nm && !out.includes(nm)) out.push(nm);
    });
    return out;
  } catch {
    return [];
  }
}

export async function GET(req) {
  const admin = getSupabaseAdmin();
  if (!admin) {
    return jsonResp({ configured: false, needsSeed: false, items: [], collections: [], meta: {} });
  }

  try {
    const auth = await authenticateEdgeRequest(req, admin, { allowGuest: true });
    if (!auth.ok) {
      return jsonResp(
        { error: auth.error, accessDenied: Boolean(auth.accessDenied), code: auth.code || '' },
        auth.status
      );
    }

    const callerEmail = auth.caller.email;
    const isGuest = auth.caller.role === 'guest';
    const isAdmin = isAdminRole(auth.caller.role);

    const itemsQuery = isGuest
      ? `${admin.url}/rest/v1/shared_catalog_items?status=eq.Approved&vis=eq.Public&select=id,data,status,vis&order=id.desc`
      : isAdmin
      ? `${admin.url}/rest/v1/shared_catalog_items?status=neq.Deleted&select=id,data,status,vis&order=id.desc`
      : !isEditorOrAbove(auth.caller.role)
      ? `${admin.url}/rest/v1/shared_catalog_items?status=eq.Approved&select=id,data,status,vis&order=id.desc`
      : `${admin.url}/rest/v1/shared_catalog_items?status=neq.Deleted&select=id,data,status,vis&order=id.desc`;

    const colQuery = isGuest
      ? `${admin.url}/rest/v1/shared_collections?vis=eq.Public&select=id,tier,vis,owner_email,data&order=updated_at.desc`
      : `${admin.url}/rest/v1/shared_collections?or=(tier.in.(official,shared),owner_email.eq.${encodeURIComponent(callerEmail)})&select=id,tier,vis,owner_email,data&order=updated_at.desc`;

    const [itemsRes, colsRes, metaRes, userTeams] = await Promise.all([
      fetch(itemsQuery, { headers: admin.headers, cache: 'no-store' }),
      fetch(colQuery, { headers: admin.headers, cache: 'no-store' }),
      isGuest
        ? Promise.resolve(null)
        : fetch(`${admin.url}/rest/v1/shared_workspace_meta?key=neq.access_policy&select=key,data`, {
            headers: admin.headers,
            cache: 'no-store',
          }),
      resolveCallerTeams(admin, auth.caller, auth.dbUser),
    ]);

    if (!itemsRes.ok || !colsRes.ok) {
      return jsonResp({ error: 'Failed to load shared workspace from database' }, 502);
    }

    const rawItems = await itemsRes.json();
    const rawCols = await colsRes.json();
    const rawMeta = metaRes && metaRes.ok ? await metaRes.json() : [];

    const meta = {};
    (Array.isArray(rawMeta) ? rawMeta : []).forEach((m) => {
      if (m && m.key && m.key !== 'access_policy') meta[m.key] = m.data;
    });

    const tree = !isGuest && Array.isArray(meta.categories_tree) ? meta.categories_tree : [];
    const catMap = buildTreeCatMap(tree);
    const allShares = !isGuest && Array.isArray(meta.direct_shares) ? meta.direct_shares : [];

    const visibleItems = (Array.isArray(rawItems) ? rawItems : [])
      .map((row) => ({
        ...(row.data || {}),
        id: row.id,
        status: row.status || (row.data && row.data.status) || 'Draft',
        vis: row.vis || (row.data && row.data.vis) || 'Internal',
      }))
      .filter((item) => canServerViewItem(item, auth.caller, catMap, allShares, userTeams));

    const collections = (Array.isArray(rawCols) ? rawCols : [])
      .map((row) => ({
        ...(row.data || {}),
        id: row.id,
        tier: row.tier || (row.data && row.data.tier) || 'shared',
        vis: row.vis || (row.data && row.data.vis) || 'Internal',
        ownerEmail: row.owner_email || '',
      }))
      .filter((col) => {
        if (isAdmin) return true;
        if (isGuest) return col.vis === 'Public';
        if (col.vis === 'Restricted' && col.tier !== 'personal') return false;
        if (col.tier === 'personal') return String(col.ownerEmail || '').toLowerCase() === callerEmail;
        return true;
      });

    const anyCheck = await fetch(`${admin.url}/rest/v1/shared_catalog_items?select=id&limit=1`, {
      headers: admin.headers,
      cache: 'no-store',
    });
    const anyRows = anyCheck.ok ? await anyCheck.json() : [];
    const needsSeed = Array.isArray(anyRows) && anyRows.length === 0;

    const cleanActivities = Array.isArray(meta.activities)
      ? meta.activities.filter((a) => a && !['act-1', 'act-2', 'act-3', 'act-4'].includes(String(a.id)))
      : null;

    const scopedShares = isGuest
      ? null
      : isEditorOrAbove(auth.caller.role)
      ? allShares
      : allShares.filter(
          (s) =>
            s &&
            (s.grantee === auth.caller.name ||
              String(s.grantee || '').toLowerCase() === callerEmail ||
              userTeams.includes(s.grantee))
        );

    return jsonResp({
      configured: true,
      needsSeed,
      items: visibleItems,
      collections,
      tree: !isGuest && Array.isArray(meta.categories_tree) ? meta.categories_tree : null,
      activities: !isGuest ? cleanActivities : null,
      requiredIds: !isGuest && Array.isArray(meta.required_ids) ? meta.required_ids : null,
      flaggedIds: !isGuest && Array.isArray(meta.flagged_ids) ? meta.flagged_ids : null,
      searchLogs: isAdmin && Array.isArray(meta.search_logs) ? meta.search_logs : null,
      shares: scopedShares,
      namingSchemas: !isGuest && Array.isArray(meta.naming_schemas) ? meta.naming_schemas : null,
      teamAcks: !isGuest && meta.team_acks && typeof meta.team_acks === 'object' ? meta.team_acks : null,
      accessPolicy: isAdmin ? auth.policy : toPublicLoginPolicy(auth.policy),
    });
  } catch (err) {
    return safeServerError(err, 'workspace/GET', 500);
  }
}

export async function POST(req) {
  const admin = getSupabaseAdmin();
  if (!admin) return jsonResp({ error: 'Database not configured' }, 503);

  try {
    const auth = await authenticateEdgeRequest(req, admin, { allowGuest: false });
    if (!auth.ok) {
      return jsonResp(
        { error: auth.error, accessDenied: Boolean(auth.accessDenied), code: auth.code || '' },
        auth.status
      );
    }
    if (auth.caller.role === 'guest') {
      return jsonResp({ error: 'External guests have read-only portal access' }, 403);
    }

    const body = await req.json();
    const action = String(body?.action || '').trim();
    const callerEmail = String(auth.caller.email || '').trim().toLowerCase();

    if (action === 'access_policy_save') {
      if (auth.caller.role !== 'super_admin') {
        return jsonResp({ error: 'Only SuperAdmin can modify workspace whitelist & access policy' }, 403);
      }
      const saved = await saveServerAccessPolicy(admin, body.policy || {}, callerEmail);
      await writeAuthAuditLog(admin, {
        email: callerEmail,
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
      return jsonResp({ ok: true, accessPolicy: saved });
    }

    if (action === 'user_ai_mode_save') {
      if (!isAdminRole(auth.caller.role)) {
        return jsonResp({ error: 'Only Admin or SuperAdmin can change user AI mode' }, 403);
      }
      const targetEmail = normalizeEmail(body.email);
      if (!targetEmail) {
        return jsonResp({ error: 'Valid user email is required' }, 400);
      }
      const aiMode = normalizeAiMode(body.aiMode);
      const curPolicy = await fetchServerAccessPolicy(admin, { force: true });
      const nextModes = { ...(curPolicy.userAiModes || {}) };
      if (aiMode === 'standard') delete nextModes[targetEmail];
      else nextModes[targetEmail] = aiMode;
      const saved = await saveServerAccessPolicy(
        admin,
        { ...curPolicy, userAiModes: nextModes },
        callerEmail
      );
      return jsonResp({ ok: true, email: targetEmail, aiMode, accessPolicy: saved });
    }

    if (action === 'seed_if_empty') {
      if (!isAdminRole(auth.caller.role)) {
        return jsonResp({ error: 'Administrator privileges required to seed workspace' }, 403);
      }
      const anyCheck = await fetch(`${admin.url}/rest/v1/shared_catalog_items?select=id&limit=1`, {
        headers: admin.headers,
      });
      const anyRows = anyCheck.ok ? await anyCheck.json() : [];
      if (Array.isArray(anyRows) && anyRows.length > 0) {
        return jsonResp({ ok: true, alreadySeeded: true });
      }

      const items =
        Array.isArray(body.items) && body.items.length > 0
          ? body.items.slice(0, 500)
          : [GUIDE, ...SEED];
      const seedTree = Array.isArray(body.tree) && body.tree.length > 0 ? body.tree : TREE;
      const collections = Array.isArray(body.collections) ? body.collections.slice(0, 100) : [];
      const metaEntries = [];
      if (Array.isArray(seedTree)) metaEntries.push({ key: 'categories_tree', data: seedTree });
      if (Array.isArray(body.activities)) metaEntries.push({ key: 'activities', data: body.activities.slice(0, 60) });
      if (Array.isArray(body.requiredIds)) metaEntries.push({ key: 'required_ids', data: body.requiredIds });

      if (items.length > 0) {
        const rows = items.map((it) => ({
          id: Number(it.id),
          data: it,
          status: it.status || 'Approved',
          vis: it.vis || 'Internal',
        }));
        await fetch(`${admin.url}/rest/v1/shared_catalog_items?on_conflict=id`, {
          method: 'POST',
          headers: { ...admin.headers, Prefer: 'resolution=ignore-duplicates,return=minimal' },
          body: JSON.stringify(rows),
        });
      }

      if (collections.length > 0) {
        const cRows = collections.map((c) => ({
          id: String(c.id),
          tier: c.tier || 'shared',
          vis: c.vis || 'Internal',
          owner_email: String(c.ownerEmail || '').toLowerCase(),
          owner_name: c.owner || '',
          data: c,
        }));
        await fetch(`${admin.url}/rest/v1/shared_collections?on_conflict=id`, {
          method: 'POST',
          headers: { ...admin.headers, Prefer: 'resolution=ignore-duplicates,return=minimal' },
          body: JSON.stringify(cRows),
        });
      }

      if (metaEntries.length > 0) {
        await fetch(`${admin.url}/rest/v1/shared_workspace_meta?on_conflict=key`, {
          method: 'POST',
          headers: { ...admin.headers, Prefer: 'resolution=ignore-duplicates,return=minimal' },
          body: JSON.stringify(metaEntries),
        });
      }

      return jsonResp({ ok: true, seeded: true });
    }

    if (action === 'item_upsert') {
      const item = body.item;
      if (!item || item.id == null) {
        return jsonResp({ error: 'Valid item payload required' }, 400);
      }
      if (JSON.stringify(item).length > 2_000_000) {
        return jsonResp({ error: 'Item payload exceeds 2 MB limit' }, 413);
      }
      const itemId = Number(item.id);
      if (!Number.isFinite(itemId)) {
        return jsonResp({ error: 'Valid numeric item id required' }, 400);
      }

      const existingRes = await fetch(
        `${admin.url}/rest/v1/shared_catalog_items?id=eq.${itemId}&select=id,status,vis,data&limit=1`,
        { headers: admin.headers, cache: 'no-store' }
      );
      const existingRows = existingRes.ok ? await existingRes.json() : [];
      const existing = Array.isArray(existingRows) && existingRows[0] ? existingRows[0] : null;
      const existingData = existing && existing.data && typeof existing.data === 'object' ? existing.data : null;

      const requestedType = String(item.type || (existingData && existingData.type) || 'doc');
      const isSharedResource = SHARED_RES_TYPES.has(requestedType);
      const existingIsShared = existingData ? SHARED_RES_TYPES.has(existingData.type) : isSharedResource;

      if (existing && !isEditorOrAbove(auth.caller.role)) {
        const existingOwnerEmail = String(existingData?.authorEmail || '').trim().toLowerCase();
        const isOwn = existingOwnerEmail && existingOwnerEmail === callerEmail;
        if (!isOwn || !existingIsShared || !isSharedResource) {
          return jsonResp({ error: 'Only Editors or Admins can modify existing workspace items' }, 403);
        }
      }

      const isSuggest =
        !isSharedResource && (body.mode === 'suggest' || auth.caller.role === 'member');
      if (!isSharedResource && !isEditorOrAbove(auth.caller.role) && body.mode !== 'suggest') {
        return jsonResp({ error: 'Editors or Admins can edit library standards' }, 403);
      }

      const safeItemUrl = item.url ? safeUrl(item.url, { allowMailto: false, allowUtk: true }) : '';
      const cleanBodyHtml = item.bodyHtml ? stripUnsafeHtml(item.bodyHtml) : undefined;
      const requestedVis = VALID_VIS.has(item.vis) ? item.vis : existing?.vis || 'Internal';
      let finalVis = requestedVis;
      if (finalVis === 'Public' && !isAdminRole(auth.caller.role) && !(existing?.vis === 'Public' && isEditorOrAbove(auth.caller.role))) {
        finalVis = existing?.vis && existing.vis !== 'Public' ? existing.vis : 'Internal';
      }

      const cleanItem = isSuggest
        ? {
            ...item,
            id: itemId,
            url: safeItemUrl,
            ...(cleanBodyHtml !== undefined ? { bodyHtml: cleanBodyHtml } : {}),
            status: 'Review',
            vis: 'Internal',
            author: auth.caller.name || item.author || 'Member',
            authorEmail: callerEmail,
          }
        : {
            ...item,
            id: itemId,
            url: safeItemUrl,
            ...(cleanBodyHtml !== undefined ? { bodyHtml: cleanBodyHtml } : {}),
            status: item.status || (isSharedResource ? 'Approved' : 'Draft'),
            vis: finalVis,
            author: (existingData && existingData.author) || item.author || auth.caller.name || 'Team',
            authorEmail: (existingData && existingData.authorEmail) || callerEmail,
          };

      if (cleanItem.status === 'Approved' && !isAdminRole(auth.caller.role)) {
        if (!isSharedResource) {
          if (!existing || existing.status !== 'Approved') {
            cleanItem.status = 'Review';
          }
        }
      }

      const row = {
        id: itemId,
        data: cleanItem,
        status: cleanItem.status,
        vis: cleanItem.vis,
        updated_at: new Date().toISOString(),
      };

      const res = await fetch(`${admin.url}/rest/v1/shared_catalog_items?on_conflict=id`, {
        method: 'POST',
        headers: { ...admin.headers, Prefer: 'resolution=merge-duplicates,return=representation' },
        body: JSON.stringify(row),
      });
      if (!res.ok) {
        return jsonResp({ error: 'Item save failed' }, 502);
      }
      return jsonResp({ ok: true, item: cleanItem });
    }

    if (action === 'item_comment') {
      const itemId = Number(body.itemId);
      const comment = body.comment;
      if (!Number.isFinite(itemId) || !comment || !String(comment.t || '').trim()) {
        return jsonResp({ error: 'Valid itemId and comment required' }, 400);
      }
      const curRes = await fetch(
        `${admin.url}/rest/v1/shared_catalog_items?id=eq.${itemId}&select=id,data,status,vis&limit=1`,
        { headers: admin.headers, cache: 'no-store' }
      );
      const curRows = curRes.ok ? await curRes.json() : [];
      if (!Array.isArray(curRows) || !curRows[0]) {
        return jsonResp({ error: 'Item not found' }, 404);
      }
      const existingData = curRows[0].data || {};
      const itemObj = { ...existingData, id: curRows[0].id, status: curRows[0].status, vis: curRows[0].vis };
      const metaRes = await fetch(
        `${admin.url}/rest/v1/shared_workspace_meta?key=in.(categories_tree,direct_shares)&select=key,data`,
        { headers: admin.headers, cache: 'no-store' }
      );
      const metaRows = metaRes.ok ? await metaRes.json() : [];
      const treeRow = metaRows.find((m) => m.key === 'categories_tree');
      const sharesRow = metaRows.find((m) => m.key === 'direct_shares');
      const userTeams = await resolveCallerTeams(admin, auth.caller, auth.dbUser);
      if (!canServerViewItem(itemObj, auth.caller, buildTreeCatMap(treeRow?.data || []), sharesRow?.data || [], userTeams)) {
        return jsonResp({ error: 'Forbidden' }, 403);
      }

      const nextComment = {
        ...comment,
        t: String(comment.t).slice(0, 4000),
        by: auth.caller.name || auth.caller.email,
        byEmail: callerEmail,
      };
      const nextComments = [...(Array.isArray(existingData.c) ? existingData.c : []), nextComment].slice(-200);
      const updated = { ...existingData, c: nextComments };
      await fetch(`${admin.url}/rest/v1/shared_catalog_items?id=eq.${itemId}`, {
        method: 'PATCH',
        headers: admin.headers,
        body: JSON.stringify({ data: updated, updated_at: new Date().toISOString() }),
      });
      return jsonResp({ ok: true, item: updated });
    }

    if (action === 'item_delete') {
      const itemId = Number(body.id);
      if (!Number.isFinite(itemId)) return jsonResp({ error: 'Valid item id required' }, 400);
      if (!isAdminRole(auth.caller.role)) {
        const curRes = await fetch(
          `${admin.url}/rest/v1/shared_catalog_items?id=eq.${itemId}&select=status,data&limit=1`,
          { headers: admin.headers }
        );
        const curRows = curRes.ok ? await curRes.json() : [];
        const cur = Array.isArray(curRows) && curRows[0];
        const isAuthorEmail = cur && String(cur.data?.authorEmail || '').toLowerCase() === callerEmail;
        const isAuthorSharedRes = cur && SHARED_RES_TYPES.has(cur.data?.type) && isAuthorEmail;
        if (!cur || (!isAuthorSharedRes && (cur.status !== 'Draft' || !isAuthorEmail))) {
          return jsonResp({ error: 'Only Admins or authors can delete' }, 403);
        }
      }
      await fetch(`${admin.url}/rest/v1/shared_catalog_items?id=eq.${itemId}`, {
        method: 'PATCH',
        headers: admin.headers,
        body: JSON.stringify({ status: 'Deleted', updated_at: new Date().toISOString() }),
      });
      return jsonResp({ ok: true, deletedId: itemId });
    }

    if (action === 'collection_upsert') {
      const col = body.collection;
      if (!col || !col.id) return jsonResp({ error: 'Collection id required' }, 400);
      const colId = String(col.id).trim();
      const existingRes = await fetch(
        `${admin.url}/rest/v1/shared_collections?id=eq.${encodeURIComponent(colId)}&select=id,tier,vis,owner_email&limit=1`,
        { headers: admin.headers, cache: 'no-store' }
      );
      const existingRows = existingRes.ok ? await existingRes.json() : [];
      const existingCol = Array.isArray(existingRows) && existingRows[0] ? existingRows[0] : null;
      if (existingCol && !isAdminRole(auth.caller.role)) {
        if (existingCol.tier === 'official') {
          return jsonResp({ error: 'Only Admins can modify Official Kits' }, 403);
        }
        if (existingCol.tier === 'shared' && !isEditorOrAbove(auth.caller.role)) {
          return jsonResp({ error: 'Editors or Admins can modify Shared Kits' }, 403);
        }
        if (existingCol.tier === 'personal' && String(existingCol.owner_email || '').toLowerCase() !== callerEmail) {
          return jsonResp({ error: 'Forbidden' }, 403);
        }
      }

      const tier = col.tier === 'official' || col.tier === 'shared' ? col.tier : 'personal';
      if (tier === 'official' && !isAdminRole(auth.caller.role)) {
        return jsonResp({ error: 'Only Admins can manage Official Kits' }, 403);
      }
      if (tier === 'shared' && !isEditorOrAbove(auth.caller.role)) {
        return jsonResp({ error: 'Editors or Admins can manage Shared Kits' }, 403);
      }

      const nextVis =
        tier === 'personal'
          ? 'Restricted'
          : col.vis === 'Public' && !isAdminRole(auth.caller.role)
          ? 'Internal'
          : VALID_VIS.has(col.vis)
          ? col.vis
          : 'Internal';

      const payload = {
        ...col,
        id: colId,
        tier,
        vis: nextVis,
        ownerEmail: tier === 'personal' ? callerEmail : col.ownerEmail || callerEmail,
        owner: col.owner || auth.caller.name,
      };
      const row = {
        id: colId,
        tier,
        vis: nextVis,
        owner_email: String(payload.ownerEmail || '').toLowerCase(),
        owner_name: String(payload.owner || ''),
        data: payload,
        updated_at: new Date().toISOString(),
      };
      const res = await fetch(`${admin.url}/rest/v1/shared_collections?on_conflict=id`, {
        method: 'POST',
        headers: { ...admin.headers, Prefer: 'resolution=merge-duplicates,return=representation' },
        body: JSON.stringify(row),
      });
      if (!res.ok) return jsonResp({ error: 'Collection save failed' }, 502);
      return jsonResp({ ok: true, collection: payload });
    }

    if (action === 'collection_delete') {
      const id = String(body.id || '').trim();
      if (!id) return jsonResp({ error: 'Collection id required' }, 400);
      const curRes = await fetch(
        `${admin.url}/rest/v1/shared_collections?id=eq.${encodeURIComponent(id)}&select=id,tier,owner_email&limit=1`,
        { headers: admin.headers }
      );
      const curRows = curRes.ok ? await curRes.json() : [];
      const cur = Array.isArray(curRows) && curRows[0];
      if (!cur) return jsonResp({ ok: true, deletedId: id });
      if (!isAdminRole(auth.caller.role)) {
        if (cur.tier !== 'personal' && !isEditorOrAbove(auth.caller.role)) {
          return jsonResp({ error: 'Forbidden' }, 403);
        }
        if (cur.tier === 'personal' && String(cur.owner_email || '').toLowerCase() !== callerEmail) {
          return jsonResp({ error: 'Forbidden' }, 403);
        }
      }
      await fetch(`${admin.url}/rest/v1/shared_collections?id=eq.${encodeURIComponent(id)}`, {
        method: 'DELETE',
        headers: admin.headers,
      });
      return jsonResp({ ok: true, deletedId: id });
    }

    if (action === 'meta_sync') {
      const key = String(body.key || '').trim();
      const memberAllowedKeys = ['activities', 'flagged_ids', 'search_logs', 'team_acks'];
      const editorAllowedKeys = ['categories_tree', 'required_ids', 'direct_shares', 'naming_schemas'];
      if (!memberAllowedKeys.includes(key) && !editorAllowedKeys.includes(key)) {
        return jsonResp({ error: 'Invalid metadata key' }, 400);
      }
      if (editorAllowedKeys.includes(key) && !isEditorOrAbove(auth.caller.role)) {
        return jsonResp({ error: 'Editor or Admin privileges required' }, 403);
      }

      let dataToSave = body.data;
      if (key === 'team_acks' && !isAdminRole(auth.caller.role)) {
        const curRes = await fetch(
          `${admin.url}/rest/v1/shared_workspace_meta?key=eq.team_acks&select=data&limit=1`,
          { headers: admin.headers, cache: 'no-store' }
        );
        const curRows = curRes.ok ? await curRes.json() : [];
        const existingAcks = (Array.isArray(curRows) && curRows[0] && curRows[0].data) || {};
        const incoming = body.data && typeof body.data === 'object' ? body.data : {};
        const nextAcks = { ...existingAcks };
        if (auth.caller.name && incoming[auth.caller.name] && typeof incoming[auth.caller.name] === 'object') {
          nextAcks[auth.caller.name] = incoming[auth.caller.name];
        }
        if (callerEmail && incoming[callerEmail] && typeof incoming[callerEmail] === 'object') {
          nextAcks[callerEmail] = incoming[callerEmail];
        }
        dataToSave = nextAcks;
      } else if (key === 'activities' && !isAdminRole(auth.caller.role)) {
        const curRes = await fetch(
          `${admin.url}/rest/v1/shared_workspace_meta?key=eq.activities&select=data&limit=1`,
          { headers: admin.headers, cache: 'no-store' }
        );
        const curRows = curRes.ok ? await curRes.json() : [];
        const existingActs = Array.isArray(curRows?.[0]?.data) ? curRows[0].data : [];
        const seenIds = new Set(existingActs.map((a) => a && a.id).filter(Boolean));
        const incoming = Array.isArray(body.data) ? body.data : [];
        const newEntries = incoming
          .filter((a) => a && a.id && !seenIds.has(a.id))
          .slice(0, 10)
          .map((a) => ({
            ...a,
            actor: auth.caller.name || a.actor,
            actorEmail: callerEmail,
          }));
        dataToSave = [...newEntries, ...existingActs].slice(0, 60);
      }

      await fetch(`${admin.url}/rest/v1/shared_workspace_meta?on_conflict=key`, {
        method: 'POST',
        headers: { ...admin.headers, Prefer: 'resolution=merge-duplicates,return=minimal' },
        body: JSON.stringify({ key, data: dataToSave, updated_at: new Date().toISOString() }),
      });
      return jsonResp({ ok: true });
    }

    return jsonResp({ error: 'Unknown workspace action' }, 400);
  } catch (err) {
    return safeServerError(err, 'workspace/POST', 500);
  }
}
