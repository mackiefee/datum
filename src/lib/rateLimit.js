const buckets = new Map();
const MAX_BUCKETS = 2000;

function pruneBuckets(now) {
  if (buckets.size <= MAX_BUCKETS) return;
  for (const [k, entry] of buckets.entries()) {
    if (!entry || entry.resetAt <= now) {
      buckets.delete(k);
    }
  }
  while (buckets.size > MAX_BUCKETS) {
    const oldest = buckets.keys().next().value;
    if (oldest === undefined) break;
    buckets.delete(oldest);
  }
}

export function clientIpKey(req, suffix = 'default') {
  const fwd = String(req?.headers?.get('x-forwarded-for') || '').split(',')[0].trim();
  const real = String(req?.headers?.get('x-real-ip') || '').trim();
  const ip = fwd || real || 'local';
  return `${suffix}:${ip}`;
}

export function checkRateLimit(key, { limit = 30, windowMs = 60_000 } = {}) {
  const now = Date.now();
  pruneBuckets(now);
  let entry = buckets.get(key);
  if (!entry || entry.resetAt <= now) {
    entry = { count: 0, resetAt: now + windowMs };
    buckets.set(key, entry);
  }
  entry.count += 1;
  const remaining = Math.max(0, limit - entry.count);
  return {
    allowed: entry.count <= limit,
    remaining,
    resetAt: entry.resetAt,
  };
}
