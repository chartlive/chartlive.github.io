import asyncio, json
from playwright.async_api import async_playwright

JS = r"""
async () => {
  const out = {};
  const wsTest = (url, ms=6000) => new Promise(res => {
    let done=false; const t0=Date.now();
    let ws;
    const finish=(o)=>{ if(done) return; done=true; try{ws&&ws.close()}catch(e){}; res(o); };
    try { ws = new WebSocket(url); } catch(e) { return finish({url, err:String(e)}); }
    ws.onopen = () => { };
    ws.onmessage = (e) => finish({url, ok:true, ms:Date.now()-t0, sample:String(e.data).slice(0,180)});
    ws.onerror = () => finish({url, ok:false, err:"error", ms:Date.now()-t0});
    ws.onclose = (ev) => finish({url, ok:false, err:"close "+ev.code, ms:Date.now()-t0});
    setTimeout(()=>finish({url, ok:false, err:"timeout"}), ms);
  });
  const rest = async (url) => {
    const t0=Date.now();
    try { const r = await fetch(url, {cache:'no-store'}); const tx = await r.text(); return {url, status:r.status, ms:Date.now()-t0, body:tx.slice(0,160)}; }
    catch(e) { return {url, status:0, ms:Date.now()-t0, err:String(e)}; }
  };
  out.ws = [];
  out.ws.push(await wsTest("wss://fstream.binance.com/stream?streams=btcusdt@ticker"));
  out.ws.push(await wsTest("wss://fstream.binance.com:9443/stream?streams=btcusdt@ticker"));
  out.ws.push(await wsTest("wss://stream.binance.com:9443/stream?streams=btcusdt@ticker"));
  out.ws.push(await wsTest("wss://data-stream.binance.vision/stream?streams=btcusdt@ticker"));
  out.rest = [];
  out.rest.push(await rest("https://fapi.binance.com/fapi/v1/ticker/24hr?symbol=BTCUSDT"));
  out.rest.push(await rest("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT"));
  out.rest.push(await rest("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1m&limit=3"));
  return out;
}
"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context()
        pg = await ctx.new_page()
        await pg.goto("https://dannyyoon7.github.io/market-live/", wait_until="domcontentloaded")
        out = await pg.evaluate(JS)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        await b.close()

asyncio.run(main())
