// Shared allowlists so the functions can't be used as an open proxy.
const PAGE = [/(^|\.)pinterest\.[a-z.]{2,6}$/, /^pin\.it$/, /(^|\.)cosmos\.so$/];
const IMG = [/(^|\.)pinimg\.com$/, /(^|\.)cosmos\.so$/, /(^|\.)cosmos-cdn\.[a-z]+$/, /(^|\.)imgix\.net$/];
export const okPage = h => PAGE.some(r => r.test(h));
export const okImg = h => IMG.some(r => r.test(h)) || okPage(h);
export function parse(u) {
  try { const x = new URL(u); return x.protocol === 'https:' || x.protocol === 'http:' ? x : null } catch { return null }
}
export const UA = 'Mozilla/5.0 (compatible; CreativeStudioBot/1.0; +https://github.com)';
