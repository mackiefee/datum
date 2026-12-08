// Planit Data Library — Supabase Edge Function: Public Share Preflight & Sanitizer
// Implements Section 17 security rules: Approved-only, attachment allow-list, and internal link stripping.

const DEFAULT_ALLOWED_ORIGINS = [
  "https://datum.planit.studio",
  "http://localhost:3000",
  "http://127.0.0.1:3000",
];

function getCorsHeaders(req: Request): Record<string, string> {
  const configured = (Deno.env.get("ALLOWED_ORIGINS") || "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  const allowlist = configured.length ? configured : DEFAULT_ALLOWED_ORIGINS;
  const origin = req.headers.get("origin") || "";
  const allowedOrigin = allowlist.includes(origin) ? origin : allowlist[0];
  return {
    "Access-Control-Allow-Origin": allowedOrigin,
    "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
    "Vary": "Origin",
  };
}

function parseLink(l: unknown): [number, string] {
  if (Array.isArray(l)) return [Number(l[0]), String(l[1] || "soft")];
  if (l && typeof l === "object") {
    const o = l as { to?: unknown; id?: unknown; kind?: unknown };
    return [Number(o.to ?? o.id), String(o.kind || "soft")];
  }
  return [Number(l), "soft"];
}

Deno.serve(async (req: Request) => {
  const corsHeaders = getCorsHeaders(req);
  if (req.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }

  const authHeader = req.headers.get("authorization") || "";
  if (!/^Bearer\s+\S{10,}$/i.test(authHeader)) {
    return new Response(JSON.stringify({ error: "Missing or invalid authorization token" }), {
      status: 401,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }

  try {
    const { action = "preflight", item, allItems = [], categoryVis = "Internal", clearedAttachmentIds = [] } =
      await req.json();

    if (!item) {
      return new Response(JSON.stringify({ error: "Missing target item" }), {
        status: 400,
        headers: { ...corsHeaders, "Content-Type": "application/json" },
      });
    }

    // Extract image/attachment references ![caption](img:id)
    const imgMatches = [...(item.body || "").matchAll(/!\[([^\]]*)\]\(img:(\w+)\)/g)].map((m) => ({
      id: m[2],
      caption: m[1] || `Attachment ${m[2]}`,
      cleared: clearedAttachmentIds.includes(m[2]),
    }));

    // Inspect outgoing links to see which point to non-public internal items
    const nonPublicLinks = (item.links || [])
      .map((l: unknown) => {
        const [targetId, kind] = parseLink(l);
        const target = allItems.find((x: { id: number }) => x.id === targetId);
        return target ? { id: target.id, title: target.title, kind, vis: target.vis || "Internal" } : null;
      })
      .filter((x: { vis: string } | null) => x && x.vis !== "Public");

    const blockers: string[] = [];
    if (item.status !== "Approved") {
      blockers.push(`Item status is "${item.status}". Only Published (Approved) items can be made Public.`);
    }
    if (categoryVis === "Restricted") {
      blockers.push("Item resides in a Restricted category. Move it or override via Admin before publishing.");
    }

    if (action === "render_public") {
      if (item.status !== "Approved" || item.vis !== "Public") {
        return new Response(JSON.stringify({ error: "Resource is not publicly available" }), {
          status: 403,
          headers: { ...corsHeaders, "Content-Type": "application/json" },
        });
      }
      // Strip non-cleared attachments from body
      const sanitizedBody = (item.body || "").replace(
        /!\[([^\]]*)\]\(img:(\w+)\)/g,
        (full: string, caption: string, id: string) =>
          clearedAttachmentIds.includes(id) ? full : `> [Internal attachment omitted: ${caption || id}]`
      );
      return new Response(
        JSON.stringify({
          id: item.id,
          title: item.title,
          desc: item.desc,
          body: sanitizedBody,
          url: item.url || "",
          upd: item.upd,
          tags: item.tags || [],
          publicLinks: (item.links || [])
            .map((l: unknown) => {
              const [tid, kind] = parseLink(l);
              const t = allItems.find((x: { id: number }) => x.id === tid);
              return t ? { id: t.id, title: t.title, kind, clickable: t.vis === "Public" && t.status === "Approved" } : null;
            })
            .filter(Boolean),
        }),
        { headers: { ...corsHeaders, "Content-Type": "application/json" } }
      );
    }

    return new Response(
      JSON.stringify({
        eligible: blockers.length === 0,
        blockers,
        attachments: imgMatches,
        nonPublicLinks,
        strippedFields: ["Comments & @mentions", "Version history & Rollback", "Author emails", "Dependency graph"],
      }),
      { headers: { ...corsHeaders, "Content-Type": "application/json" } }
    );
  } catch (err) {
    console.error("[public-share] error:", err);
    return new Response(JSON.stringify({ error: "Request processing failed" }), {
      status: 400,
      headers: { ...corsHeaders, "Content-Type": "application/json" },
    });
  }
});
