// GET /api/config -> the Supabase project's public URL and anon key (both are meant to be public;
// row-level security in supabase/schema.sql keeps each person's items private).
export default function handler(req, res) {
  const url = process.env.SUPABASE_URL || '', anonKey = process.env.SUPABASE_ANON_KEY || '';
  res.setHeader('cache-control', 'no-store');
  if (!url || !anonKey) return res.status(404).json({ error: 'Accounts are not set up' });
  res.status(200).json({ url, anonKey });
}
