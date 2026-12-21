/* ══════════════════════════════════════════════════════════════════════
   마켓라이브 v4.12.22 · 🔗 기사 공유 초단축 주소 프론트 (Cloudflare Pages 'marketlive-short')
   ─ https://s.marketlive.kr/{6자리}  →  https://chartlive-proxy.chartlive.workers.dev/{경로}
   ─ Cloudflare Pages Custom Domain(외부 DNS CNAME 1줄: s → marketlive-short.pages.dev)
   ─ 봇(카톡·텔레그램 스크랩)에게는 워커가 만든 OG HTML 200, 사람에게는 302 딥링크를 그대로 전달.
   ─ 루트(/)는 marketlive.kr 로 302.
   ══════════════════════════════════════════════════════════════════════ */
const UPSTREAM = 'https://chartlive-proxy.chartlive.workers.dev';
const PASS_HEADERS = ['content-type', 'location', 'cache-control', 'x-share', 'retry-after'];

export default {
  async fetch(request) {
    const u = new URL(request.url);
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return new Response('method not allowed', { status: 405, headers: { 'content-type': 'text/plain; charset=utf-8' } });
    }
    if (u.pathname === '/' || u.pathname === '') {
      return new Response(null, { status: 302, headers: { location: 'https://marketlive.kr/', 'cache-control': 'no-store' } });
    }
    const headers = new Headers();
    const ua = request.headers.get('user-agent');
    if (ua) headers.set('user-agent', ua);
    headers.set('accept', request.headers.get('accept') || '*/*');
    const al = request.headers.get('accept-language');
    if (al) headers.set('accept-language', al);
    let r;
    try {
      r = await fetch(UPSTREAM + u.pathname + u.search, { method: request.method, headers, redirect: 'manual' });
    } catch (_) {
      return new Response('upstream unavailable', { status: 502, headers: { 'content-type': 'text/plain; charset=utf-8', 'cache-control': 'no-store' } });
    }
    const outH = new Headers();
    for (const k of PASS_HEADERS) {
      const v = r.headers.get(k);
      if (v) outH.set(k, v);
    }
    outH.set('x-short-front', 's.marketlive.kr');
    return new Response(request.method === 'HEAD' ? null : r.body, { status: r.status, headers: outH });
  },
};
