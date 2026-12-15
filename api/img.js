// GET /api/img?u=<image url>  ->  the image, same-origin, so the app can read its colours.
import { okImg, parse, UA } from './_hosts.js';
const MAX = 8 * 1024 * 1024;
export default async function handler(req, res) {
  const u = parse(String(req.query.u || ''));
  if (!u || !okImg(u.hostname)) return res.status(400).send('Only Pinterest and Cosmos images');
  try {
    const r = await fetch(u, { headers: { 'user-agent': UA, accept: 'image/*' }, signal: AbortSignal.timeout(10000) });
    const type = r.headers.get('content-type') || '';
    if (!r.ok || !type.startsWith('image/')) return res.status(502).send('Not an image');
    const buf = Buffer.from(await r.arrayBuffer());
    if (buf.length > MAX) return res.status(413).send('Image too large');
    res.setHeader('content-type', type);
    res.setHeader('cache-control', 'public, s-maxage=86400, max-age=86400');
    res.setHeader('x-content-type-options', 'nosniff');
    res.status(200).send(buf);
  } catch { res.status(502).send('Could not fetch the image') }
}
