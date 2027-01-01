// Run from the repository root. Only public pages and transient synthetic ranking.
const { chromium } = require('../frontend/node_modules/playwright');
const { spawn } = require('node:child_process');
const { setTimeout: delay } = require('node:timers/promises');
// Use --compose to audit an already running stack with its mounted public data.
const compose = process.argv.includes('--compose');
const local = compose ? 'http://localhost:3000' : 'http://127.0.0.1:32817';
const web = 'https://careerlens-web-weld.vercel.app';
const api = 'https://careerlens-api-phi.vercel.app';
const safe = s => /^[a-zA-Z0-9._:-]{1,100}$/.test(s ?? '') ? s : '-';
async function visit(browser, origin, paths, round) {
  const context = await browser.newContext({ serviceWorkers: 'block' });
  try {
    for (const path of paths) {
      const page = await context.newPage();
      const pending = [];
      await page.route('**/*', route => {
        const req = route.request(), url = new URL(req.url());
        const allowed = url.origin === origin && (req.method() === 'GET' ||
          (req.method() === 'POST' && url.pathname === '/api/v1/demo/recommendations' && req.postDataJSON().synthetic === true));
        return allowed ? route.continue() : route.abort();
      });
      page.on('response', res => {
        const url = new URL(res.url());
        if (res.request().resourceType() !== 'document' && !/^\/(api|occupations-data)\//.test(url.pathname)) return;
        const row = { time: new Date().toISOString(), round, path: url.pathname, status: res.status(), id: safe(res.headers()['x-request-id']), edge: safe(res.headers()['x-vercel-id']) };
        row.type = res.headers()['content-type']?.split(';')[0];
        pending.push((async () => {
          if (res.headers()['content-type']?.includes('application/json')) {
            const body = await res.json().catch(() => null);
            if (body?.code) row.code = safe(body.code);
            if (body?.request_id) row.id = safe(body.request_id);
            if (body?.status) row.state = safe(body.status);
            if (body?.checks) row.checks = [body.checks.database,body.checks.cache].map(safe);
            if (Array.isArray(body)) row.count = body.length;
            if (body?.results) row.rankCount = body.results.length;
            if (body?.fallback) row.fallback = safe(body.fallback);
            if (url.pathname.endsWith('/features')) row.features = [body?.uploads,body?.private_essays,body?.chat].map(safe);
          }
          return row;
        })());
      });
      try {
        await page.goto(origin + path, { waitUntil: 'domcontentloaded', timeout: 25000 });
        if (path === '/occupations') {
          await page.getByText(/source-derived|real dataset is unavailable/i).first().waitFor({timeout:25000});
        } else {
          await page.waitForLoadState('networkidle',{timeout:20000});
        }
        const text = await page.locator('body').innerText();
        if (path === '/occupations') console.log(text.match(/[\d,]+ rated occupations|[\d,]+ source-derived|real dataset is unavailable/gi));
        console.log(origin, path, text.match(/API (?:unavailable|ready|needs attention)|Storage request failed|catalog (?:is )?unavailable|Synthetic student profile|How CareerLens works|Explore occupations|Search roles|Admin sign in|Sign in to continue|Fictional example|Career copilot|Company comparison|No roles found/gi) ?? []);
      } catch (e) { console.log(new Date().toISOString(),origin,path,e.name,e.message.match(/net::\w+/)?.[0]); }
      console.log(JSON.stringify(await Promise.all(pending)));
      await page.close();
    }
  } finally { await context.close(); }
}
(async () => {
  const browser = await chromium.launch();
  const server = compose ? null : spawn(process.execPath, ['node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p','32817'], { cwd:'frontend',stdio:'ignore',env:{...process.env,CAREERLENS_API_INTERNAL_URL:'http://127.0.0.1:8000',NEXT_TELEMETRY_DISABLED:'1'} });
  try {
    console.log(browser.version(), process.version);
    for (let i=0;server && i<40;i++) {
      if (server.exitCode !== null) throw Error('Local server exited');
      if (await fetch(local).then(r=>r.ok,()=>false)) break;
      await delay(250);
    }
    const paths=['/','/demo','/roles','/occupations','/methodology','/api/v1/health/ready','/api/v1/features','/demo/entry-sheet','/demo/skill-gap','/companies','/compare','/copilot','/profile','/dashboard','/sign-in'];
    await visit(browser,web,paths,1);
    await visit(browser,api,['/health/live','/health/ready','/api/v1/roles?limit=1'],1);
    await visit(browser,local,paths,1);
    await visit(browser,web,['/','/demo','/roles','/occupations','/api/v1/health/ready'],2);
  } finally { server?.kill(); await browser.close(); }
})().catch(e=>{ console.error(e.name); process.exitCode=1; });
