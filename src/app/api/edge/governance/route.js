import { runGovernanceScanLogic } from '../../../../lib/edgeLogic.js';
import { authenticateEdgeRequest, getSupabaseAdmin, isEditorOrAbove, safeServerError } from '../../../../lib/edgeAuth.js';

export const runtime = 'edge';

export async function POST(req) {
  try {
    const auth = await authenticateEdgeRequest(req, getSupabaseAdmin(), { allowGuest: false });
    if (!auth.ok) {
      return new Response(
        JSON.stringify({ error: auth.error, accessDenied: Boolean(auth.accessDenied), code: auth.code || '' }),
        { status: auth.status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } }
      );
    }
    if (!isEditorOrAbove(auth.caller.role)) {
      return new Response(JSON.stringify({ error: 'Editors or Admins required to run governance scan' }), {
        status: 403,
        headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
      });
    }
    const body = await req.json();
    const result = runGovernanceScanLogic(body);
    return new Response(JSON.stringify(result), {
      status: 200,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  } catch (err) {
    return safeServerError(err, 'edge/governance', 400);
  }
}
