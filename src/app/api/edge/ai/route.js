import { runAiEdgeLogic } from '../../../../lib/edgeLogic.js';
import { authenticateEdgeRequest, fetchServerAccessPolicy, getSupabaseAdmin, safeServerError } from '../../../../lib/edgeAuth.js';
import { getUserAiMode, normalizeAiMode } from '../../../../lib/accessPolicy.js';
import { checkRateLimit } from '../../../../lib/rateLimit.js';

export const runtime = 'edge';

const MODE_INSTRUCTIONS = {
  standard: 'Tone & Persona (Standard): Be clear, concise, helpful, and professional.',
  concise: 'Tone & Persona (Concise): Be ultra-direct, structured with concise bullets and exact technical parameters, skipping filler.',
  fun: 'Tone & Persona (Fun): Be playful, witty, upbeat, and entertaining with light engineering metaphors while delivering accurate technical answers.',
};

async function callOpenAiCompatible({ url, apiKey, model, systemPrompt, userPrompt, extraHeaders = {} }) {
  if (!apiKey) return null;
  try {
    const resp = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${apiKey}`,
        ...extraHeaders,
      },
      body: JSON.stringify({
        model,
        temperature: 0.35,
        max_tokens: 1600,
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userPrompt },
        ],
      }),
    });
    if (!resp.ok) return null;
    const json = await resp.json();
    return json?.choices?.[0]?.message?.content?.trim() || null;
  } catch {
    return null;
  }
}

const GEMINI_MODEL_CHAIN = [
  'gemini-2.5-flash-lite',
  'gemini-2.5-flash',
  'gemini-2.0-flash',
];
const geminiCooldownUntil = new Map();

async function callGemini({ apiKey, model, systemPrompt, userPrompt, temperature = 0.35 }) {
  if (!apiKey) return null;
  const cooldown = geminiCooldownUntil.get(model) || 0;
  if (cooldown > Date.now()) return null;
  try {
    const generationConfig = { temperature, maxOutputTokens: 2048 };
    if (model === 'gemini-2.5-flash') {
      generationConfig.thinkingConfig = { thinkingBudget: 0 };
    }
    const payload = {
      systemInstruction: { parts: [{ text: systemPrompt }] },
      contents: [{ role: 'user', parts: [{ text: userPrompt }] }],
      generationConfig,
    };
    const resp = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      }
    );
    if (!resp.ok) {
      if (resp.status === 429) {
        geminiCooldownUntil.set(model, Date.now() + 15 * 60 * 1000);
      } else if (resp.status === 404) {
        geminiCooldownUntil.set(model, Date.now() + 24 * 60 * 60 * 1000);
      }
      return null;
    }
    const json = await resp.json();
    return json?.candidates?.[0]?.content?.parts?.[0]?.text?.trim() || null;
  } catch {
    return null;
  }
}

async function callLlmChain({ systemPrompt, userPrompt, temperature = 0.25 }) {
  const geminiKey = process.env.GEMINI_API_KEY || '';
  const groqKey = process.env.GROQ_API_KEY || '';
  const openRouterKey = process.env.OPENROUTER_API_KEY || '';
  const openaiKey = process.env.OPENAI_API_KEY || '';
  if (!geminiKey && !groqKey && !openRouterKey && !openaiKey) return null;

  if (geminiKey) {
    const customModel =
      process.env.EDGE_AI_MODEL && /gemini/i.test(process.env.EDGE_AI_MODEL)
        ? process.env.EDGE_AI_MODEL.trim()
        : '';
    const modelsToTry = customModel
      ? [customModel, ...GEMINI_MODEL_CHAIN.filter((m) => m !== customModel)]
      : GEMINI_MODEL_CHAIN;
    for (const model of modelsToTry) {
      const text = await callGemini({
        apiKey: geminiKey,
        model,
        systemPrompt,
        userPrompt,
        temperature,
      });
      if (text) return text;
    }
  }

  if (groqKey) {
    const text = await callOpenAiCompatible({
      url: 'https://api.groq.com/openai/v1/chat/completions',
      apiKey: groqKey,
      model: process.env.GROQ_MODEL || 'llama-3.3-70b-versatile',
      systemPrompt,
      userPrompt,
    });
    if (text) return text;
  }

  if (openRouterKey) {
    const text = await callOpenAiCompatible({
      url: 'https://openrouter.ai/api/v1/chat/completions',
      apiKey: openRouterKey,
      model: process.env.OPENROUTER_MODEL || 'meta-llama/llama-3.3-70b-instruct:free',
      systemPrompt,
      userPrompt,
      extraHeaders: { 'X-Title': 'Datum AI' },
    });
    if (text) return text;
  }

  if (openaiKey) {
    const model =
      process.env.EDGE_AI_MODEL && !/(gemini|claude)/i.test(process.env.EDGE_AI_MODEL)
        ? process.env.EDGE_AI_MODEL
        : 'gpt-4o-mini';
    const text = await callOpenAiCompatible({
      url: 'https://api.openai.com/v1/chat/completions',
      apiKey: openaiKey,
      model,
      systemPrompt,
      userPrompt,
    });
    if (text) return text;
  }

  return null;
}

function deterministicRewrite(selection, mode = 'improve') {
  const txt = String(selection || '').trim();
  if (!txt) return '';
  let out = txt;
  if (mode === 'concise') {
    out = txt
      .replace(/\b(in order to|for the purpose of)\b/gi, 'to')
      .replace(/\b(please make sure that|please note that|it is recommended that|make sure that)\s+/gi, '')
      .replace(/\s+/g, ' ')
      .trim()
      .replace(/^([a-z])/, (m, c) => c.toUpperCase());
  } else if (mode === 'action') {
    out = txt.replace(/^(we need to|users should|you should|please)\s+/i, '').trim();
    out = out.replace(/^([a-z])/, (m, c) => c.toUpperCase());
    if (!/^(Verify|Confirm|Check|Ensure|Submit|Review|Audit|Export|Configure|Run|Update)\b/.test(out)) {
      out = 'Verify ' + out.charAt(0).toLowerCase() + out.slice(1);
    }
  } else {
    out = txt
      .replace(/\s+/g, ' ')
      .replace(/\bshall be\b/gi, 'must be')
      .replace(/\bshould make sure to\b/gi, 'must')
      .replace(/^([a-z])/, (m, c) => c.toUpperCase());
    if (out.length > 25 && !/[.!?]$/.test(out)) out += '.';
  }
  return out;
}

function stripRewriteWrappers(text, fallback) {
  let out = String(text || '').trim();
  if (!out) return fallback;
  out = out.replace(/^```(?:\w+)?\s*/i, '').replace(/\s*```$/i, '').trim();
  if (
    (out.startsWith('"') && out.endsWith('"') && out.length > 2) ||
    (out.startsWith("'") && out.endsWith("'") && out.length > 2)
  ) {
    out = out.slice(1, -1).trim();
  }
  return out || fallback;
}

async function synthesizeWithOptionalLlm(body, baseResult, aiMode = 'standard') {
  const query = String(body?.query || '').trim().slice(0, 4000);
  if (!query) return null;

  const sources = baseResult?.sources || [];
  const hasAnyKey = Boolean(
    process.env.GEMINI_API_KEY ||
      process.env.GROQ_API_KEY ||
      process.env.OPENROUTER_API_KEY ||
      process.env.OPENAI_API_KEY
  );
  if (!hasAnyKey) return null;

  const history = Array.isArray(body?.history)
    ? body.history
        .slice(-10)
        .filter((m) => m && m.text)
        .map((m) => `${m.role === 'user' ? 'User' : 'Assistant'}: ${String(m.text).slice(0, 320)}`)
        .join('\n')
    : '';

  const contextBlock = sources
    .map((s) => `[${s.index}] ${s.title}${s.sectionTitle ? ` (§ ${s.sectionTitle})` : ''}\n${s.excerpt}`)
    .join('\n\n');

  const modePrompt = MODE_INSTRUCTIONS[aiMode] || MODE_INSTRUCTIONS.standard;

  const systemPrompt = [
    'You are Datum AI, an expert BIM / AEC, Autodesk Revit, Dynamo, pyRevit, and engineering Second Brain assistant.',
    modePrompt,
    'Knowledge rules:',
    '1. If relevant library excerpts, personal tasks, or private notes are provided below AND directly answer the user question, prioritize them and preserve [1], [2], [3] citation markers inline after claims.',
    '2. IMPORTANT: If the user is just greeting you or making casual conversation that the provided excerpts do NOT directly answer, ignore the excerpts completely and do NOT output [1], [2] citation markers.',
    '3. If no exact document in the library answers the question, answer using general BIM, Revit, Dynamo, pyRevit, and AEC engineering knowledge.',
    '4. If [LIVE REVIT CONTEXT] is provided, use the exact open model name, active view, selected elements, and model health numbers to give practical advice.',
    '5. When the user asks you to perform an action in Revit, append one or more action tags at the very end of your reply:',
    '   [[REVIT_ACTION:isolate_warnings|Isolate Warnings in 3D]]',
    '   [[REVIT_ACTION:isolate_duplicates|Isolate Duplicates in 3D]]',
    '   [[REVIT_ACTION:isolate_cad|Isolate CAD Imports]]',
    '   [[REVIT_ACTION:isolate_inplace|Isolate In-Place Families]]',
    '   [[REVIT_ACTION:isolate_no_fire_rating|Isolate Walls Without Fire Rating]]',
    '   [[REVIT_ACTION:pin_levels_grids|Pin All Levels & Grids]]',
    '   [[REVIT_ACTION:run_audit|Run Model Health Audit]]',
    '   [[REVIT_ACTION:open_room_sets|Open Room Sets]]',
    '6. Reply in the same language as the user question (Ukrainian or English). Keep formatting clean and concise.',
  ].join('\n');

  const rawRevit = body?.revitContext
    ? typeof body.revitContext === 'string'
      ? body.revitContext
      : JSON.stringify(body.revitContext)
    : '';
  const revitCtxBlock = rawRevit ? `[LIVE REVIT CONTEXT]\n${rawRevit.slice(0, 12000)}` : '';

  const userPrompt = [
    revitCtxBlock,
    history ? `Conversation history:\n${history}` : '',
    contextBlock ? `Retrieved library excerpts:\n${contextBlock}` : 'Retrieved library excerpts: (none matched — use general Revit/BIM/engineering knowledge)',
    `Question: ${query}`,
  ]
    .filter(Boolean)
    .join('\n\n');

  const temp = aiMode === 'fun' ? 0.55 : 0.25;
  return callLlmChain({ systemPrompt, userPrompt, temperature: temp });
}

export async function POST(req) {
  try {
    const admin = getSupabaseAdmin();
    const auth = await authenticateEdgeRequest(req, admin, { allowGuest: false, allowRevitScope: true });
    if (!auth.ok) {
      return new Response(
        JSON.stringify({ error: auth.error, accessDenied: Boolean(auth.accessDenied), code: auth.code || '' }),
        { status: auth.status, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } }
      );
    }

    const callerEmail = String(auth.caller?.email || '').trim().toLowerCase();
    const rl = checkRateLimit(`ai:${callerEmail || 'local'}`, { limit: 20, windowMs: 60_000 });
    if (!rl.allowed) {
      return new Response(JSON.stringify({ error: 'Rate limit exceeded. Wait a minute before sending more AI queries.' }), {
        status: 429,
        headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
      });
    }

    const rawBody = await req.json();
    const policy =
      (admin ? await fetchServerAccessPolicy(admin, { force: true }).catch(() => null) : null) ||
      auth?.policy ||
      null;
    const aiMode = normalizeAiMode(policy && callerEmail ? getUserAiMode(policy, callerEmail) : 'standard');

    // Enforce caller identity & payload size caps server-side
    const body = {
      ...(rawBody || {}),
      query: String(rawBody?.query || '').slice(0, 4000),
      items: Array.isArray(rawBody?.items) ? rawBody.items.slice(0, 150) : [],
      history: Array.isArray(rawBody?.history) ? rawBody.history.slice(-10) : [],
      userRole: auth.caller.role,
      userName: auth.caller.name,
      userEmail: callerEmail,
    };

    if (body.action === 'rewrite_selection') {
      const selection = String(rawBody?.selection || rawBody?.query || '').trim().slice(0, 4000);
      const rawMode = String(rawBody?.mode || 'improve').toLowerCase();
      const mode = ['improve', 'concise', 'action'].includes(rawMode) ? rawMode : 'improve';
      if (!selection) {
        return new Response(JSON.stringify({ ok: false, error: 'Selection text is required' }), {
          status: 400,
          headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
        });
      }
      const modeDirective =
        mode === 'concise'
          ? 'Make the text concise and direct without dropping any technical numbers, BIM parameter names, standards codes, or requirements.'
          : mode === 'action'
          ? 'Rewrite the text as a clear, actionable imperative instruction or checklist item suitable for an engineering SOP.'
          : 'Improve clarity, grammar, and technical precision while preserving exact technical numbers, codes, and meaning.';
      const systemPrompt = [
        'You rewrite selected spans inside BIM / AEC standard documentation for Datum.',
        modeDirective,
        'Rules: Keep the exact same language as the input (Ukrainian or English). Return ONLY the rewritten text — no quotes, no markdown fences, no commentary.',
      ].join('\n');
      const docTitle = String(rawBody?.docTitle || '').trim().slice(0, 120);
      const userPrompt = (docTitle ? `Document: ${docTitle}\n\n` : '') + selection;
      const llmOut = await callLlmChain({ systemPrompt, userPrompt, temperature: 0.2 });
      const fallback = deterministicRewrite(selection, mode);
      const text = llmOut ? stripRewriteWrappers(llmOut, fallback) : fallback;
      return new Response(
        JSON.stringify({ ok: true, text, llm: Boolean(llmOut), mode, aiMode }),
        { status: 200, headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } }
      );
    }

    const baseResult = runAiEdgeLogic(body);
    const llmAnswer =
      body.action !== 'summarize' && !(baseResult?.creatorMatch && aiMode === 'standard')
        ? await synthesizeWithOptionalLlm(body, baseResult, aiMode)
        : null;

    const result = llmAnswer
      ? (() => {
          const citedNums = new Set([...String(llmAnswer).matchAll(/\[(\d+)\]/g)].map((m) => Number(m[1])));
          const filteredSources =
            citedNums.size > 0 ? (baseResult?.sources || []).filter((s) => citedNums.has(Number(s.index))) : [];
          return {
            ...baseResult,
            answer: llmAnswer,
            sources: filteredSources,
            llm: true,
            aiMode,
            actions: baseResult?.actions ? { ...baseResult.actions, noResultsGap: false } : baseResult?.actions,
          };
        })()
      : { ...baseResult, aiMode };

    return new Response(JSON.stringify(result), {
      status: 200,
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' },
    });
  } catch (err) {
    return safeServerError(err, 'edge/ai', 400);
  }
}
