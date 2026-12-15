// GET /api/unfurl?url=<pin, board or Cosmos link>  ->  { title, images: [url...] }
import { okPage, okImg, parse, UA } from './_hosts.js';

const decode = s => s.replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#x2F;/g, '/').replace(/\\u002F/g, '/').replace(/\\\//g, '/');

async function get(url, hops = 0) {
  const u = parse(url);
  if (!u || !okPage(u.hostname)) throw new Error('Only Pinterest and Cosmos links are supported');
  const r = await fetch(u, { redirect: 'manual', headers: { 'user-agent': UA, accept: 'text/html,application/rss+xml,*/*' }, signal: AbortSignal.timeout(8000) });
  if (r.status >= 300 && r.status < 400 && r.headers.get('location') && hops < 4) return get(new URL(r.headers.get('location'), u).href, hops + 1);
  if (!r.ok) throw new Error('The site answered ' + r.status);
  const text = (await r.text()).slice(0, 3_000_000);
  return { url: u, text };
}

// Pinterest image URLs come in sizes (236x, 474x, 564x, 736x, originals). Keep one per image, the largest we see.
function collect(text) {
  const out = new Map(), rank = s => ({ originals: 5, '1200x': 4, '736x': 3, '564x': 2, '474x': 1 }[s] || 0);
  const add = raw => {
    const u = parse(decode(raw)); if (!u || !okImg(u.hostname)) return;
    const m = u.hostname.endsWith('pinimg.com') && u.pathname.match(/^\/([^/]+)\/(.+)$/);
    if (m) {
      if (!/^(\d+x(\d+)?|originals)$/.test(m[1])) return; // skip logos, avatars and other app assets
      // Small thumbnails (236x, 474x...) are upgraded to the 736x size, which every pin has.
      const size = rank(m[1]) >= 3 ? m[1] : '736x', r = rank(size), k = m[2], prev = out.get(k);
      if (!prev || r > prev.r) out.set(k, { r, u: `https://i.pinimg.com/${size}/${k}` }); return
    }
    if (/\.(svg|ico)(\?|$)/i.test(u.pathname) || /avatar|profile|logo|favicon/i.test(u.href)) return;
    const k = u.origin + u.pathname; if (!out.has(k)) out.set(k, { r: 0, u: u.href });
  };
  for (const m of text.matchAll(/<meta[^>]+(?:property|name)=["'](?:og:image|twitter:image)(?::src)?["'][^>]*content=["']([^"']+)/gi)) add(m[1]);
  for (const m of text.matchAll(/<meta[^>]+content=["']([^"']+)["'][^>]*(?:property|name)=["'](?:og:image|twitter:image)/gi)) add(m[1]);
  for (const m of text.matchAll(/https?:(?:\/|\\\/|\\u002F){2}i\.pinimg\.com(?:\/|\\\/|\\u002F)[^"'\s<>)\\]+(?:\\\/[^"'\s<>)\\]+)*/g)) add(m[0]);
  for (const m of text.matchAll(/https?:(?:\/|\\\/|\\u002F){2}[a-z0-9.-]*cosmos[a-z0-9.-]*\.(?:so|net|com)(?:\/|\\\/|\\u002F)[^"'\s<>)]+?\.(?:jpe?g|png|webp|gif|avif)(?:\?[^"'\s<>)]*)?/gi)) add(m[0]);
  return [...out.values()].map(x => x.u);
}

export default async function handler(req, res) {
  res.setHeader('cache-control', 's-maxage=600, stale-while-revalidate=3600');
  if (req.query.ping) return res.status(200).json({ ok: true });
  try {
    const raw = String(req.query.url || '').trim();
    let page = await get(raw);
    const title = decode((page.text.match(/<meta[^>]+property=["']og:title["'][^>]*content=["']([^"']+)/i) || page.text.match(/<title>([^<]*)/i) || [])[1] || '').trim();
    let images = collect(page.text);
    // Pinterest boards: the public RSS feed lists the board's pins.
    const segs = page.url.pathname.split('/').filter(Boolean);
    if (/pinterest\./.test(page.url.hostname) && segs.length === 2 && !['pin', 'search', 'ideas'].includes(segs[0])) {
      try { const rss = await get(`https://${page.url.hostname}/${segs[0]}/${segs[1]}.rss`); const more = collect(rss.text); images = [...new Set([...more, ...images])] } catch { }
    }
    res.status(200).json({ title, url: page.url.href, images: images.slice(0, 48) });
  } catch (e) {
    res.status(400).json({ error: e.message || 'Could not read that link' });
  }
}
