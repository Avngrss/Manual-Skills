// Read-only guard for Playwright MCP (--init-page). While the agent looks at a stand, requests that can change data
// (POST, PUT, PATCH, DELETE) are blocked. `qa_cases.py stand` switches the mode; no file or an expired one = read-only.
// It protects from an accident, not from intent: Playwright MCP is not a security boundary.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const work = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../../qa-artifacts/case-design/_work');
const guarded = new WeakSet<object>();

function state(): { mode?: string; until?: number; allow?: string[] } {
  try {
    return JSON.parse(fs.readFileSync(path.join(work, 'stand.json'), 'utf8'));
  } catch {
    return {};
  }
}

function graphqlRead(body: string | null): boolean {
  try {
    const parsed = JSON.parse(body || '');
    const queries = (Array.isArray(parsed) ? parsed : [parsed]).map(x => x.query);
    return queries.length > 0 && queries.every(q => typeof q === 'string' && /^\s*(query\b|\{)/.test(q) && !/\bmutation\b/.test(q));
  } catch {
    return false;
  }
}

export default async ({ page }: { page: any }) => {
  const context = page.context();
  if (guarded.has(context)) return;
  guarded.add(context);
  await context.route('**/*', async (route: any) => {
    const request = route.request(), method = request.method();
    if (['GET', 'HEAD', 'OPTIONS'].includes(method)) return route.fallback();
    const s = state(), url = new URL(request.url());
    const open = (s.mode === 'login' || s.mode === 'write') && Date.now() < (s.until || 0);
    if (open || (s.allow || []).includes(`${method} ${url.pathname}`) || graphqlRead(request.postData())) return route.fallback();
    fs.mkdirSync(work, { recursive: true });
    fs.appendFileSync(path.join(work, 'stand-blocked.log'), `${method} ${url.pathname}\n`);
    return route.abort('blockedbyclient');
  });
};
