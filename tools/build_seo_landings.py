#!/usr/bin/env python3
"""v4.12.47 · SEO 전용 랜딩 페이지 6장 생성기 (독립 HTML · 공통 다크 네이비 & 골드 디자인).

  생성 위치 (확장자 없는 클린 URL — GitHub Pages 가 /{slug}/ → /{slug}/index.html 로 서빙):
    lotto/index.html         — 로또 번호 생성기
    kimp/index.html          — 김치프리미엄 실시간 · 김프 계산기
    liquidation/index.html   — 코인 청산맵
    night-futures/index.html — 코스피200 야간선물 · 나스닥 선물추종
    paper-trade/index.html   — 무료 주식·코인 선물 모의투자
    heatmap/index.html       — 국내주식 · 미국주식 히트맵

  실행: python3 tools/build_seo_landings.py
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://marketlive.kr"
OG_IMG = "https://marketlive.kr/icons/og-share.png?v=4.12.48"
VER = "4.12.48"
CTA_TEXT = "🚀 마켓라이브에서 실시간으로 열기 →"

SLUGS = ["lotto", "kimp", "liquidation", "night-futures", "paper-trade", "heatmap"]

# ──────────────────────────────────────────────────────────────
# 공통 CSS (모든 페이지 동일 — 다크 네이비 & 골드 · 모바일 390 / PC 1280 반응형)
# ──────────────────────────────────────────────────────────────
BASE_CSS = r"""
:root{color-scheme:dark;--gold:#f5c451;--gold2:#ffe08a;--amber:#f59e0b;--txt:#eef2f9;--sub:#b9c4d8;--mut:#8491a6;--line:rgba(245,196,81,.22);--up:#f6465d;--down:#2f7cf6}
*{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;background:radial-gradient(120% 60% at 50% 0%,#162038 0%,#0b111e 52%,#070b14 100%) no-repeat;background-color:#0b111e;color:var(--txt);font-family:"Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Malgun Gothic","Apple SD Gothic Neo",sans-serif;line-height:1.7;word-break:keep-all;overflow-x:hidden}
a{color:var(--gold)}
a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
.wrap{width:min(1120px,100%);margin:0 auto;padding:0 18px}
.skip{position:absolute;left:-9999px;top:0;background:#f5c451;color:#1a1206;padding:8px 12px;border-radius:0 0 10px 0;font-weight:800;z-index:99}
.skip:focus{left:0}
/* ── 헤더 ── */
.hd{position:sticky;top:0;z-index:30;background:rgba(9,14,25,.88);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);border-bottom:1px solid rgba(245,196,81,.14)}
.hd .wrap{display:flex;align-items:center;gap:9px;height:58px}
.hd .brand{display:flex;align-items:center;gap:9px;color:#fff;font-weight:800;font-size:17px;letter-spacing:-.3px;text-decoration:none;white-space:nowrap}
.hd .brand img{width:32px;height:32px;border-radius:9px;box-shadow:0 0 0 1px rgba(245,196,81,.35)}
.hd .brand i{font-style:normal;color:var(--gold)}
.hd .tag{font-size:10.5px;font-weight:700;color:#ffe2a0;border:1px solid rgba(245,196,81,.4);border-radius:999px;padding:2px 8px;white-space:nowrap}
.hd nav{margin-left:auto;display:flex;align-items:center;gap:12px;font-size:13px}
.hd nav a{color:#c9d3e4;text-decoration:none;font-weight:600;white-space:nowrap}
.hd nav a.go{color:#1a1206;background:linear-gradient(120deg,#ffe08a,#f0b94a);padding:7px 13px;border-radius:999px;font-weight:800}
@media(max-width:560px){.hd .tag{display:none}.hd nav a.lnk{display:none}}
/* ── 히어로 ── */
.hero{display:grid;gap:22px;padding:24px 0 8px}
@media(min-width:920px){.hero{grid-template-columns:1.06fr .94fr;align-items:center;gap:36px;padding:44px 0 14px}}
.crumb{display:flex;flex-wrap:wrap;gap:7px;font-size:12px;color:var(--mut);margin-bottom:12px}
.crumb a{color:#b9c4d8;text-decoration:none}
.crumb a:hover{color:var(--gold)}
.eyebrow{display:inline-flex;align-items:center;gap:6px;font-size:12px;font-weight:700;color:#ffe2a0;background:rgba(245,196,81,.1);border:1px solid rgba(245,196,81,.32);border-radius:999px;padding:4px 11px;margin-bottom:14px}
h1{margin:0;font-size:clamp(27px,5.2vw,41px);line-height:1.24;letter-spacing:-1px;color:#fff;font-weight:800}
h1 .ac{color:var(--gold2)}
h1 .h1s{display:block;margin-top:10px;font-size:clamp(15px,2.5vw,20px);line-height:1.48;letter-spacing:-.3px;font-weight:700;color:#ffd98a}
.lead{margin:14px 0 0;font-size:15.5px;line-height:1.78;color:#d3dcea;max-width:640px}
.lead b{color:#fff}
.cta{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:54px;padding:0 22px;margin-top:20px;border-radius:14px;background:linear-gradient(120deg,#ffe08a,#f0b94a);color:#1a1206!important;font-size:16.5px;font-weight:800;text-decoration:none;letter-spacing:-.2px;border:1px solid rgba(255,236,180,.85);box-shadow:0 10px 26px rgba(245,180,70,.26);transition:transform .15s ease}
.cta:hover{transform:translateY(-1px)}
.cta:active{transform:scale(.985)}
.ctanote{margin:9px 0 0;font-size:12.5px;color:var(--mut)}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin-top:16px;padding:0;list-style:none}
.chips li{font-size:12px;font-weight:600;color:#c9d3e4;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.1);border-radius:999px;padding:4px 10px}
/* ── 화면 예시(목업) 카드 ── */
.mock{background:linear-gradient(180deg,rgba(22,30,50,.96),rgba(11,17,30,.98));border:1px solid rgba(245,196,81,.32);border-radius:20px;padding:14px 14px 12px;box-shadow:0 22px 54px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,232,170,.08);min-width:0}
.mock-top{display:flex;align-items:center;gap:8px;font-size:11.5px;color:#8f9db2;margin-bottom:12px}
.mock-top .dots{display:inline-flex;gap:4px}
.mock-top .dots i{width:7px;height:7px;border-radius:50%;background:#3a4560;display:block}
.mock-top .live{margin-left:auto;font-size:10.5px;font-weight:700;color:#ffe2a0;border:1px solid rgba(245,196,81,.35);border-radius:999px;padding:1px 7px;white-space:nowrap}
.mock-note{margin-top:10px;font-size:11px;color:#7f8ca1;text-align:center;line-height:1.6}
/* ── 섹션 ── */
section.blk{padding:34px 0 4px}
.kick{display:inline-flex;font-size:12px;font-weight:700;color:var(--gold);letter-spacing:.2px;margin-bottom:6px}
h2{margin:0;font-size:clamp(20px,3.2vw,26px);line-height:1.35;letter-spacing:-.6px;color:#fff;font-weight:800}
.sub{margin:8px 0 0;font-size:14.5px;color:var(--sub);max-width:740px}
.grid{display:grid;gap:12px;margin-top:16px}
@media(min-width:600px){.g2{grid-template-columns:1fr 1fr}}
@media(min-width:920px){.g3{grid-template-columns:repeat(3,1fr)}.g4{grid-template-columns:repeat(4,1fr)}}
.card{background:linear-gradient(180deg,rgba(22,30,50,.9),rgba(12,18,32,.95));border:1px solid rgba(245,196,81,.18);border-radius:16px;padding:16px 16px 15px;min-width:0}
.card .em{font-size:20px;display:block;margin-bottom:6px;line-height:1.2}
.card h3{margin:0;font-size:15.5px;color:#fff;letter-spacing:-.3px;line-height:1.45}
.card p{margin:6px 0 0;font-size:13.5px;color:var(--sub);line-height:1.72}
.card a{font-weight:700}
.steps{display:grid;gap:10px;margin-top:16px}
@media(min-width:800px){.steps{grid-template-columns:repeat(2,1fr)}}
.step{display:flex;gap:12px;background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:13px 14px;min-width:0}
.step .n{flex:0 0 auto;width:26px;height:26px;border-radius:9px;display:grid;place-items:center;background:rgba(245,196,81,.16);border:1px solid rgba(245,196,81,.4);color:#ffe2a0;font-weight:800;font-size:13px}
.step b{display:block;font-size:14.5px;color:#fff;line-height:1.5}
.step p{margin:3px 0 0;font-size:13px;color:var(--sub);line-height:1.68}
.terms{margin:14px 0 0;background:linear-gradient(180deg,rgba(22,30,50,.72),rgba(12,18,32,.82));border:1px solid rgba(245,196,81,.18);border-radius:16px;padding:4px 16px}
.terms > div{padding:11px 0;border-bottom:1px solid rgba(255,255,255,.07)}
.terms > div:last-child{border-bottom:0}
.terms dt{margin:0;font-size:14px;font-weight:800;color:#ffe2a0}
.terms dd{margin:3px 0 0;font-size:13.5px;color:var(--sub);line-height:1.7}
.faq{display:grid;gap:8px;margin-top:14px}
details{background:rgba(255,255,255,.03);border:1px solid rgba(245,196,81,.18);border-radius:14px}
summary{cursor:pointer;list-style:none;padding:13px 15px;font-size:14.5px;font-weight:700;color:#eef2f9;line-height:1.55;display:flex;gap:8px}
summary::-webkit-details-marker{display:none}
summary::before{content:"Q";flex:0 0 auto;color:var(--gold);font-weight:800}
details[open] summary{color:#ffe2a0}
.ans{padding:0 15px 14px 33px;font-size:13.5px;color:var(--sub);line-height:1.78}
.ans b{color:#eef2f9}
.caution{margin-top:16px;padding:14px 16px;border-radius:16px;background:rgba(245,158,11,.07);border:1px solid rgba(245,158,11,.32)}
.caution b{display:block;color:#ffdc9a;font-size:14px;margin-bottom:6px}
.caution ul{margin:0;padding:0;list-style:none;display:grid;gap:5px}
.caution li{position:relative;padding-left:14px;font-size:13px;color:#c9d3e4;line-height:1.68}
.caution li::before{content:"•";position:absolute;left:0;color:#f59e0b}
.band{margin-top:36px;padding:26px 18px;border-radius:22px;text-align:center;background:radial-gradient(90% 140% at 50% 0%,rgba(245,196,81,.16),rgba(15,22,38,.96) 62%);border:1px solid rgba(245,196,81,.4)}
.band h2{font-size:clamp(19px,3vw,25px)}
.band p{margin:8px auto 0;font-size:13.5px;color:var(--sub);max-width:580px}
.band .cta{margin-top:16px}
.rel{display:grid;gap:10px;margin-top:16px}
@media(min-width:600px){.rel{grid-template-columns:1fr 1fr}}
@media(min-width:960px){.rel{grid-template-columns:repeat(3,1fr)}}
.rel a{display:block;text-decoration:none;background:linear-gradient(180deg,rgba(22,30,50,.9),rgba(12,18,32,.95));border:1px solid rgba(245,196,81,.18);border-radius:16px;padding:15px;transition:border-color .15s,transform .15s}
.rel a:hover{border-color:rgba(245,196,81,.5);transform:translateY(-1px)}
.rel .re{font-size:19px;line-height:1.2}
.rel b{display:block;margin-top:6px;font-size:15px;color:#fff;line-height:1.45}
.rel span{display:block;margin-top:4px;font-size:12.5px;color:var(--sub);line-height:1.65}
.rel em{display:inline-block;margin-top:8px;font-style:normal;font-size:12px;font-weight:700;color:var(--gold)}
footer.ft{margin-top:40px;border-top:1px solid rgba(245,196,81,.16);padding:22px 0 34px;font-size:12px;color:var(--mut)}
.ft .wrap{display:grid;gap:10px;text-align:center}
.ft nav{display:flex;flex-wrap:wrap;gap:14px;justify-content:center}
.ft a{color:#c9d3e4;text-decoration:none}
.ft a:hover{color:var(--gold)}
.ft small{line-height:1.7}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important}}
"""

MOCK_CSS = {
    "lotto": r"""
.balls{display:flex;flex-wrap:wrap;gap:7px;justify-content:center;align-items:center;padding:12px 0 6px}
.ball{width:40px;height:40px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:15px;color:#182030;box-shadow:inset -3px -5px 8px rgba(0,0,0,.18),inset 3px 4px 7px rgba(255,255,255,.5),0 4px 10px rgba(0,0,0,.35)}
.b1{background:#fbc400}.b2{background:#69c8f2}.b3{background:#ff7272}.b4{background:#b9b9b9}.b5{background:#b0d840}
.plus{color:#8f9db2;font-weight:800;margin:0 1px}
@media(max-width:520px){.ball{width:32px;height:32px;font-size:12.5px}.balls{gap:5px}}
.lrow{display:flex;justify-content:space-between;gap:6px;margin-top:10px;font-size:12px;color:#c9d3e4}
.lrow span{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.09);border-radius:999px;padding:5px 10px;white-space:nowrap}
.lrow span.gold{color:#ffe2a0;border-color:rgba(245,196,81,.35);background:rgba(245,196,81,.1)}
""",
    "kimp": r"""
.kp-top{display:flex;align-items:baseline;gap:8px;font-size:12.5px;color:#b9c4d8}
.kp-big{font-size:40px;font-weight:800;color:#ff8a7a;letter-spacing:-1px;line-height:1.15;margin:2px 0 0;font-variant-numeric:tabular-nums}
.kp-sub{font-size:11.5px;color:#7f8ca1;margin:2px 0 10px}
.kp-rows{display:grid;gap:6px}
.kp-row{display:flex;justify-content:space-between;gap:10px;font-size:12.5px;padding:8px 11px;border-radius:10px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07)}
.kp-row span{color:#9aa8bd}
.kp-row b{color:#eef2f9;font-variant-numeric:tabular-nums}
.kp-bar{height:8px;border-radius:99px;background:linear-gradient(90deg,#2f7cf6,#2a3350 45%,#2a3350 55%,#f6465d);margin:14px 4px 4px;position:relative}
.kp-bar i{position:absolute;top:-4px;left:64%;width:3px;height:16px;border-radius:2px;background:#ffe08a;box-shadow:0 0 8px #f5c451}
.kp-legend{display:flex;justify-content:space-between;font-size:10.5px;color:#7f8ca1}
.calc{margin-top:16px;background:linear-gradient(180deg,rgba(22,30,50,.92),rgba(12,18,32,.96));border:1px solid rgba(245,196,81,.28);border-radius:18px;padding:16px}
.calc-grid{display:grid;gap:10px;margin-top:12px}
@media(min-width:720px){.calc-grid{grid-template-columns:repeat(3,1fr)}}
.calc label{display:block;font-size:12.5px;font-weight:700;color:#c9d3e4;margin-bottom:5px}
.calc input{width:100%;height:46px;border-radius:11px;border:1px solid rgba(245,196,81,.3);background:#0d1526;color:#fff;font-size:15px;font-weight:700;padding:0 12px;font-variant-numeric:tabular-nums}
.calc input:focus{border-color:#f5c451;box-shadow:0 0 0 3px rgba(245,196,81,.16);outline:none}
.calc-out{margin-top:12px;padding:13px 14px;border-radius:13px;background:rgba(245,196,81,.08);border:1px solid rgba(245,196,81,.3);display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px}
.calc-out b{font-size:24px;letter-spacing:-.5px;color:#ff8a7a;font-variant-numeric:tabular-nums;line-height:1.2}
.calc-out b.neg{color:#7fb2ff}
.calc-out span{font-size:12.5px;color:#c9d3e4;line-height:1.6}
.calc-formula{margin:10px 0 0;font-size:12px;color:#8f9db2;line-height:1.7}
.calc-btns{margin-top:10px;display:flex;gap:8px;flex-wrap:wrap}
.calc-btns button{cursor:pointer;font:inherit;font-size:12px;font-weight:700;color:#ffe2a0;background:rgba(245,196,81,.12);border:1px solid rgba(245,196,81,.35);border-radius:999px;padding:6px 12px}
""",
    "liquidation": r"""
.lq-head{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12.5px;font-weight:700;color:#eef2f9;margin-bottom:8px}
.lq-tabs{display:flex;gap:4px;margin-left:auto;flex-wrap:wrap}
.lq-tabs i{font-style:normal;font-size:10.5px;color:#9aa8bd;padding:2px 7px;border-radius:7px;background:rgba(255,255,255,.05)}
.lq-tabs i.on{background:rgba(245,196,81,.2);color:#ffe2a0}
.lq-wrap{position:relative;border-radius:12px;overflow:hidden;border:1px solid rgba(255,255,255,.08);background:#0a1120}
.lq-grid{display:grid;grid-template-columns:repeat(16,1fr);gap:2px;padding:6px}
.lq-grid i{display:block;aspect-ratio:1/1.08;border-radius:2px;background:rgba(70,80,140,.12)}
.lq-grid i.h1{background:rgba(96,108,232,.24)}.lq-grid i.h2{background:rgba(130,102,255,.4)}.lq-grid i.h3{background:rgba(245,180,60,.52)}.lq-grid i.h4{background:rgba(255,210,90,.72)}.lq-grid i.h5{background:rgba(255,240,170,.92)}
.lq-price{position:absolute;left:0;right:0;top:56%;border-top:1px dashed #ffe08a;pointer-events:none}
.lq-price b{position:absolute;right:5px;top:-17px;font-size:10px;line-height:1.5;color:#1a1206;background:#ffe08a;padding:0 6px;border-radius:5px}
.lq-axis{display:flex;justify-content:space-between;padding:5px 8px 7px;font-size:10px;color:#7f8ca1}
.lq-foot{display:flex;align-items:center;gap:8px;margin-top:9px;font-size:10.5px;color:#8f9db2}
.lq-grad{flex:1;height:6px;border-radius:99px;background:linear-gradient(90deg,#3a3f6e,#6a5cf0,#f5b43c,#ffe9a8)}
.lq-real{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px}
.lq-real div{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:7px 8px;text-align:center}
.lq-real span{display:block;font-size:10px;color:#8f9db2}
.lq-real b{display:block;font-size:12px;color:#eef2f9;margin-top:1px}
""",
    "night-futures": r"""
.fut-badges{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px}
.fut-badges span{font-size:10.5px;font-weight:700;padding:2px 8px;border-radius:999px;border:1px solid rgba(245,196,81,.3);color:#ffe2a0;background:rgba(245,196,81,.08)}
.fut-rows{display:grid;gap:6px}
.fut-row{display:grid;grid-template-columns:1fr auto 62px;align-items:center;gap:8px;padding:9px 10px;border-radius:11px;background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.07)}
.fut-row .nm{min-width:0}
.fut-row .nm b{display:block;font-size:12.5px;color:#eef2f9;line-height:1.4;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fut-row .nm span{font-size:10.5px;color:#8f9db2}
.fut-row .px{text-align:right;font-variant-numeric:tabular-nums}
.fut-row .px b{display:block;font-size:13px;color:#fff}
.fut-row .px span{font-size:11px;font-weight:700}
.up{color:var(--up)}.dn{color:var(--down)}
.fut-row svg{width:62px;height:26px;display:block}
""",
    "paper-trade": r"""
.pt-top{display:flex;align-items:baseline;justify-content:space-between;gap:8px}
.pt-top span{font-size:11.5px;color:#9aa8bd}
.pt-top b{font-size:22px;color:#fff;font-variant-numeric:tabular-nums;letter-spacing:-.4px}
.pt-pnl{font-size:12.5px;font-weight:700;margin-top:2px}
.pt-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin-top:10px}
.pt-cell{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:8px 6px;text-align:center}
.pt-cell span{display:block;font-size:10px;color:#8f9db2}
.pt-cell b{display:block;font-size:12px;color:#eef2f9;margin-top:2px}
.pt-pos{display:grid;gap:5px;margin-top:10px}
.pt-row{display:flex;align-items:center;gap:8px;font-size:12px;padding:7px 9px;border-radius:9px;background:rgba(255,255,255,.035)}
.pt-row b{color:#eef2f9;white-space:nowrap}
.pt-row em{font-style:normal;font-size:10.5px;color:#8f9db2}
.pt-row span{margin-left:auto;font-weight:700;font-variant-numeric:tabular-nums}
.pt-btns{display:flex;gap:6px;margin-top:10px}
.pt-btns span{flex:1;text-align:center;font-size:11.5px;font-weight:700;padding:8px 0;border-radius:9px;background:rgba(255,255,255,.05);color:#c9d3e4}
.pt-btns span.buy{background:rgba(246,70,93,.2);color:#ff9aa8;border:1px solid rgba(246,70,93,.35)}
.pt-btns span.sell{background:rgba(47,124,246,.2);color:#9dc0ff;border:1px solid rgba(47,124,246,.35)}
""",
    "heatmap": r"""
.hm-seg{display:flex;gap:4px;font-size:10.5px;margin-bottom:8px;flex-wrap:wrap}
.hm-seg span{padding:2px 8px;border-radius:999px;background:rgba(255,255,255,.05);color:#9aa8bd;font-weight:700}
.hm-seg span.on{background:rgba(245,196,81,.2);color:#ffe2a0}
.hm-tree{display:grid;grid-template-columns:1.35fr 1fr 1fr 1fr;grid-template-rows:62px 52px 52px;gap:4px}
.hm-t{border-radius:8px;padding:6px 8px;min-width:0;border:1px solid rgba(255,255,255,.08);overflow:hidden}
.hm-t b{display:block;font-size:11px;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.35}
.hm-t span{display:block;font-size:10.5px;font-weight:800;margin-top:1px}
.hm-t.u1{background:rgba(246,70,93,.24);border-color:rgba(246,70,93,.45)}
.hm-t.u2{background:rgba(246,70,93,.44);border-color:rgba(246,70,93,.62)}
.hm-t.d1{background:rgba(47,124,246,.24);border-color:rgba(47,124,246,.45)}
.hm-t.d2{background:rgba(47,124,246,.44);border-color:rgba(47,124,246,.62)}
.hm-t.f0{background:rgba(140,150,170,.16)}
.hm-t.u1 span,.hm-t.u2 span{color:#ffd0d8}.hm-t.d1 span,.hm-t.d2 span{color:#cfe0ff}.hm-t.f0 span{color:#c9d3e4}
.hm-t.a{grid-column:1;grid-row:1/3}.hm-t.b{grid-column:2;grid-row:1}.hm-t.c{grid-column:3;grid-row:1}.hm-t.d{grid-column:4;grid-row:1}
.hm-t.e{grid-column:2;grid-row:2}.hm-t.f{grid-column:3/5;grid-row:2}.hm-t.g{grid-column:1;grid-row:3}.hm-t.h{grid-column:2;grid-row:3}
.hm-t.i{grid-column:3;grid-row:3}.hm-t.j{grid-column:4;grid-row:3}
.hm-legend{display:flex;justify-content:space-between;margin-top:8px;font-size:10px;color:#8f9db2}
""",
}

# ──────────────────────────────────────────────────────────────
# 목업 HTML (모두 "화면 예시" 표기 — 실제 시세처럼 오해하지 않게)
# ──────────────────────────────────────────────────────────────
def mtop(label):
    return (f'<div class="mock-top"><span class="dots" aria-hidden="true"><i></i><i></i><i></i></span>'
            f'<span>{label}</span><b class="live">화면 예시</b></div>')


def lotto_mock():
    balls = [(3, 1), (11, 2), (23, 3), (31, 4), (38, 4), (44, 5)]
    h = "".join(f'<span class="ball b{c}">{n}</span>' for n, c in balls)
    return f"""
<div class="mock" role="img" aria-label="로또 번호 생성기 화면 예시: 3, 11, 23, 31, 38, 44번과 보너스 7번">
  {mtop('🎱 로또 번호 뽑기')}
  <div class="balls">{h}<span class="plus">+</span><span class="ball b1" style="opacity:.86">7</span></div>
  <div class="lrow"><span>🎯 고정수 3</span><span>🚫 제외수 10</span><span class="gold">✨ 기운 받기</span><span class="gold">🎲 섞기</span></div>
  <div class="mock-note">1~45번 · 동행복권 공식 5색 공 · 최근 10세트 저장 · 보너스 공 포함</div>
</div>"""


def kimp_mock():
    return f"""
<div class="mock" role="img" aria-label="김치프리미엄 카드 화면 예시: +5.26%">
  {mtop('💰 김치프리미엄 (김프)')}
  <div class="kp-top"><span>업비트 BTC 원화가 vs 해외 달러가</span></div>
  <div class="kp-big">+5.26%</div>
  <div class="kp-sub">예시 숫자 · 실제 값은 마켓라이브 홈 카드에서 실시간으로 확인</div>
  <div class="kp-rows">
    <div class="kp-row"><span>업비트 BTC (KRW)</span><b>140,000,000원</b></div>
    <div class="kp-row"><span>해외 BTC (USD)</span><b>$95,000</b></div>
    <div class="kp-row"><span>원/달러 환율</span><b>1,400원</b></div>
  </div>
  <div class="kp-bar"><i aria-hidden="true"></i></div>
  <div class="kp-legend"><span>역프 (국내가 싸요)</span><span>0%</span><span>김프 (국내가 비싸요)</span></div>
</div>"""


def liquidation_mock():
    # 16열 × 5행 — 결정적(비난수) 패턴으로 청산 물량 띠를 표현
    def lvl(r, c):
        import math
        clusters = [(10.5, 2.9, 2.6), (4.2, 3.6, 2.0), (14.0, 1.6, 1.6), (7.5, 0.7, 1.5)]
        v = 0.0
        for cx, cy, s in clusters:
            v = max(v, math.exp(-(((c - cx) ** 2) / (s * s) + ((r - cy) ** 2) / (s * s * 0.42))))
        v += 0.12 * math.sin(c * 1.7 + r * 2.3)
        if v < 0.16:
            return 0
        if v < 0.3:
            return 1
        if v < 0.46:
            return 2
        if v < 0.6:
            return 3
        if v < 0.76:
            return 4
        return 5

    cells = []
    for r in range(5):
        for c in range(16):
            k = lvl(r, c)
            cells.append(f'<i class="h{k}"></i>' if k else "<i></i>")
    return f"""
<div class="mock" role="img" aria-label="비트코인 청산 히트맵 화면 예시">
  {mtop('💥 거래소 종합 청산맵 · BTC')}
  <div class="lq-head"><span>BTC 무기한</span><div class="lq-tabs"><i>5분</i><i>1시간</i><i class="on">24시간</i><i>3일</i><i>1주</i></div></div>
  <div class="lq-wrap">
    <div class="lq-grid">{''.join(cells)}</div>
    <div class="lq-price"><b>현재가 $94,200</b></div>
  </div>
  <div class="lq-axis"><span>$99,000</span><span>$96,000</span><span>$93,000</span><span>$90,000</span></div>
  <div class="lq-foot"><span>낮음</span><i class="lq-grad" aria-hidden="true"></i><span>높음 · 청산 추정</span></div>
  <div class="lq-real"><div><span>1시간 실청산</span><b>$2.1M</b></div><div><span>4시간 실청산</span><b>$8.4M</b></div><div><span>24시간 실청산</span><b>$31.7M</b></div></div>
  <div class="mock-note">시간 × 가격 96구간 · OKX·Gate·Bitget 캔들 + 실청산 4대 거래소 · 추정치(참고용)</div>
</div>"""


def night_futures_mock():
    rows = [
        ("🌙 코스피200 선물 (야간)", "18:00~06:00 KST · 주간 마감 대비", "382.45", "+0.62%", "up", "0,32 8,28 16,24 24,27 32,18 40,20 48,12 56,10 62,11"),
        ("나스닥100 선물", "CME 실물 선물", "21,450.5", "+0.34%", "up", "0,26 8,24 16,18 24,20 32,15 40,12 48,13 56,8 62,7"),
        ("S&P500 선물", "CME 실물 선물", "6,012.25", "+0.21%", "up", "0,24 8,20 16,22 24,16 32,17 40,12 48,13 56,10 62,9"),
        ("다우 선물", "CME 실물 선물", "44,120", "−0.08%", "dn", "0,10 8,14 16,12 24,18 32,16 40,20 48,18 56,23 62,21"),
        ("원/달러", "CNBC", "1,398.50", "−0.15%", "dn", "0,8 8,10 16,14 24,12 32,18 40,16 48,22 56,20 62,24"),
    ]
    out = []
    for name, sub, px, chg, cls, pts in rows:
        out.append(f"""    <div class="fut-row">
      <div class="nm"><b>{name}</b><span>{sub}</span></div>
      <div class="px"><b>{px}</b><span class="{cls}">{chg}</span></div>
      <svg viewBox="0 0 62 30" aria-hidden="true"><polyline fill="none" stroke="{'#f6465d' if cls == 'up' else '#2f7cf6'}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" points="{pts}"/></svg>
    </div>""")
    return f"""
<div class="mock" role="img" aria-label="야간선물·해외선물 실시간 시세 화면 예시">
  {mtop('🌙 선물 야간 세션')}
  <div class="fut-badges"><span>야간 18:00~06:00 KST</span><span>주간 / 야간 / 전체</span><span>선물추종 (CFD) 구분 표기</span></div>
  <div class="fut-rows">
{chr(10).join(out)}
  </div>
  <div class="mock-note">화면 예시 숫자 · 실제 시세는 마켓라이브 시장 탭 선물에서 실시간으로</div>
</div>"""


def paper_trade_mock():
    return f"""
<div class="mock" role="img" aria-label="통합 모의투자 화면 예시: 1억 원 시드">
  {mtop('🎮 통합 모의투자')}
  <div class="pt-top"><span>총 평가자산</span><b>103,420,000원</b></div>
  <div class="pt-pnl up">총 수익률 +3.42% (1억 대비)</div>
  <div class="pt-grid">
    <div class="pt-cell"><span>주문가능</span><b>4,210만원</b></div>
    <div class="pt-cell"><span>주식</span><b>3,120만원</b></div>
    <div class="pt-cell"><span>코인</span><b>3,012만원</b></div>
  </div>
  <div class="pt-pos">
    <div class="pt-row"><b>삼성전자</b><em>현물 1× · 12주</em><span class="up">+1.2%</span></div>
    <div class="pt-row"><b>BTC</b><em>롱 5× · 격리</em><span class="up">+6.4%</span></div>
    <div class="pt-row"><b>TSLA</b><em>현물 1× · 3주</em><span class="dn">−0.8%</span></div>
  </div>
  <div class="pt-btns"><span class="buy">매수 · 롱</span><span class="sell">매도 · 숏</span><span>지정가</span></div>
  <div class="mock-note">1억 가상머니 · 하루 1회 무료 리필 · 로그인 없음 · 내 브라우저에만 저장</div>
</div>"""


def heatmap_mock():
    return f"""
<div class="mock" role="img" aria-label="국내주식 히트맵 화면 예시">
  {mtop('🗺️ 국장 히트맵')}
  <div class="hm-seg"><span class="on">🇰🇷 국장</span><span>🇺🇸 미장</span><span style="margin-left:auto">한국식 빨강↑ · 파랑↓</span></div>
  <div class="hm-tree">
    <div class="hm-t a u2"><b>삼성전자</b><span>+2.1%</span></div>
    <div class="hm-t b u2"><b>SK하이닉스</b><span>+3.4%</span></div>
    <div class="hm-t c u1"><b>한미반도체</b><span>+0.9%</span></div>
    <div class="hm-t d u1"><b>리노공업</b><span>+0.8%</span></div>
    <div class="hm-t e d1"><b>LG에너지솔루션</b><span>−1.2%</span></div>
    <div class="hm-t f d2"><b>POSCO홀딩스</b><span>−2.6%</span></div>
    <div class="hm-t g u1"><b>KB금융</b><span>+0.9%</span></div>
    <div class="hm-t h f0"><b>신한지주</b><span>+0.0%</span></div>
    <div class="hm-t i d1"><b>셀트리온</b><span>−0.7%</span></div>
    <div class="hm-t j u1"><b>현대차</b><span>+0.5%</span></div>
  </div>
  <div class="hm-legend"><span>타일 크기 = 시가총액 기반</span><span>색 = 등락률</span></div>
  <div class="mock-note">12섹터 × 최대 12종목(최대 144종목) · 타일 탭 → 상세 차트 · 화면 예시</div>
</div>"""


# ──────────────────────────────────────────────────────────────
# 페이지 데이터 (제목·설명·FAQ·본문 모두 이 사전에서 생성)
# ──────────────────────────────────────────────────────────────
PAGES = {
    "lotto": {
        "crumb": "로또 번호 생성기",
        "title": "로또 번호 생성기 · 무료 로또 번호 추천·당첨 번호 통계 | 마켓라이브",
        "desc": "1~45번 중 6개를 뽑는 무료 로또 번호 생성기. 고정수·제외수로 번호를 고르고 최신 회차 당첨 번호, 1·2등 배출점, 최다 출현 통계, 내 번호 QR 당첨 확인까지 로그인 없이 무료로 이용하세요.",
        "og_title": "로또 번호 생성기 · 무료 로또 번호 추천·당첨 번호 통계 | 마켓라이브",
        "og_desc": "무료 로또 번호 추천(고정수·제외수), 동행복권 기준 최신 회차 당첨 번호와 1·2등 배출점, 최다 출현 통계, QR 당첨 확인까지 한곳에서.",
        "h1": '로또 번호 <span class="ac">생성기</span><span class="h1s">무료 로또 번호 추천 · 명당 배출점 · 당첨 번호 통계</span>',
        "eyebrow": "🍀 무료 도구 · 회원가입 없음 · 앱 설치 없음",
        "lead": "1~45번 중 6개를 뽑는 <b>로또 6/45</b> 번호를 무료로 만들어 주는 도구예요. 자동 번호 뽑기부터 <b>고정수·제외수</b> 설정, <b>최신 회차 당첨 번호</b>와 <b>1·2등 배출점</b>, 전체 회차 기준 <b>번호별 통계</b>, 실물 용지 <b>QR 당첨 확인</b>까지 마켓라이브 개미놀이터에서 한 번에 쓸 수 있어요.",
        "chips": ["무료 · 0원", "로그인 없음", "동행복권 공식 기준", "모바일·PC 지원"],
        "cta_href": "/?nav=extra",
        "cta_note": "마켓라이브 하단 「개미놀이터」 탭 → 🎱 로또 번호 뽑기에서 바로 시작해요.",
        "mock": lotto_mock,
        "features": [
            ("🎱", "무료 로또 번호 추천 (자동 뽑기)", "1~45번 동행복권 공식 5색 공이 3D 추첨기에서 섞이며 <b>6개 번호 + 보너스 1개</b>를 뽑아요. 오름차순으로 정리되고 최근 10세트가 저장돼 내 번호를 다시 볼 수 있어요."),
            ("🎯", "고정수 최대 3개 · 제외수 최대 10개", "꼭 넣고 싶은 번호는 <b>고정수</b>로, 피하고 싶은 번호는 <b>제외수</b>로 골라 두면 섞을 때마다 자동으로 반영돼요. 반자동·수동 느낌으로 번호를 고를 때 편해요."),
            ("🏪", "회차 당첨 번호 · 1·2등 배출점(명당)", "동행복권 공식 발표 기준으로 <b>최신 회차 당첨 번호</b>가 매주 토요일 밤 갱신돼요. 지난 회차를 입력해 조회하고, 흔히 <b>로또 명당 배출점</b>으로 불리는 1등 배출점(자동·수동·반자동 배지)과 2등 배출점 목록도 확인할 수 있어요."),
            ("📊", "번호별 당첨 통계 HOT·COLD", "전체 회차를 집계한 <b>로또 당첨 번호 통계</b>로 <b>🔥 최다 출현 HOT TOP 5</b>와 <b>🧊 최장 미출현 COLD TOP 5</b>를 보여 줘요. 번호를 탭하면 고정수·제외수로 바로 반영돼요."),
            ("📷", "QR 티켓 당첨 확인", "동행복권 용지의 QR을 카메라로 찍거나 사진·QR 링크를 넣으면 내 번호와 최신 회차를 대조해 <b>일치 개수와 등수</b>를 표시해요."),
            ("✨", "섞기·기운 받기 재미 이펙트", "과격 섞기 14종, 기운 받기 6종 등 총 20가지 이펙트와 루나·레오 캐릭터 멘트로 1등 기운을 빌어 볼 수 있어요. (재미용 연출)"),
        ],
        "steps": [
            ("마켓라이브 열고 개미놀이터 탭", "위 버튼으로 <b>개미놀이터(모의투자 · 놀이터)</b> 탭을 열고 <b>🎱 로또 번호 뽑기</b>를 누르면 시작이에요. 로그인·설치가 필요 없어요."),
            ("원하는 번호가 있으면 고정수·제외수로", "번호 탭에서 고정수(최대 3개)나 제외수(최대 10개)를 고르고, 통계의 HOT·COLD 번호도 탭 한 번으로 반영할 수 있어요."),
            ("🎲 섞기로 번호 뽑기", "섞기를 누르면 6개 + 보너스 번호가 나오고 최근 10세트에 저장돼요. 기운 받기를 눌러 행운 연출도 볼 수 있어요."),
            ("당첨 번호·배출점·통계·QR 확인", "📜 지난 번호 조회에서 회차를 넣어 당첨 번호와 배출점을 보고, 📊 통계 불러오기로 번호별 출현을 확인하거나 📷 QR 당첨 확인으로 내 용지를 대조해 보세요."),
        ],
        "terms": [
            ("로또 6/45", "1부터 45까지의 번호 중 6개를 고르고, 추첨에서 나온 6개와 보너스 공 1개로 등수를 정하는 복권 방식이에요. 1등 확률은 1/8,145,060으로 모든 조합이 같아요."),
            ("고정수 · 제외수", "고정수는 매 게임 반드시 포함할 번호(최대 3개), 제외수는 후보에서 빼는 번호(최대 10개)예요. 번호 선택의 편의 기능이며 확률을 높여 주지는 않습니다."),
            ("HOT · COLD 번호", "HOT은 지금까지 가장 많이 나온 번호, COLD는 가장 오래 나오지 않은 번호를 뜻해요. 지난 흐름을 보는 통계일 뿐 다음 회차를 예측하지는 않아요."),
            ("명당 배출점", "1등 당첨이 많이 나온 판매점을 흔히 부르는 말이에요. 공식 명칭은 아니고 매 회차 배출점은 달라져요. 마켓라이브에서는 회차별 <b>1·2등 배출점</b>을 동행복권 기준으로 보여 줘요."),
            ("QR 당첨 확인", "실물 로또 용지에 인쇄된 QR을 읽어 그 회차의 번호와 내 번호를 자동 비교하는 기능이에요. 최종 당첨 여부는 동행복권 공식 확인을 기준으로 해야 해요."),
            ("판매 마감 · 추첨", "로또는 보통 매주 토요일 저녁 추첨하고, 판매 마감 시각과 추첨 시각은 동행복권 공지를 기준으로 해요. 모바일·온라인 판매 여부도 동행복권 안내를 확인해 주세요."),
        ],
        "faqs": [
            ("로또 번호 생성기는 무료인가요?", "네. 마켓라이브의 로또 번호 뽑기는 회원가입·로그인·앱 설치 없이 무료로 쓸 수 있습니다. 번호 뽑기와 고정수·제외수, 지난 회차 당첨 번호와 배출점, 번호별 통계, QR 당첨 확인까지 모두 무료예요."),
            ("뽑은 번호가 실제 당첨 확률을 높여 주나요?", "아니요. 로또 6/45는 1~45번 중 6개를 고르는 모든 조합의 확률이 같습니다(1등 1/8,145,060). 고정수·제외수와 HOT·COLD 통계는 번호를 고르는 재미를 돕는 참고용 정보이며 당첨을 보장하지 않아요."),
            ("최신 당첨 번호와 배출점은 언제 갱신되나요?", "동행복권 공식 발표를 기준으로 하며, 최신 회차 당첨 번호는 매주 토요일 밤 추첨 뒤 갱신됩니다. 1·2등 배출점 정보는 추첨 직후 조금 늦게 올라올 수 있어요."),
            ("내가 산 로또의 당첨 여부는 어떻게 확인하나요?", "로또 번호 뽑기 화면의 QR 당첨 확인에서 용지의 QR을 카메라로 찍거나 사진을 넣으면 내 번호와 최신 회차를 대조해 일치 개수와 등수를 보여 줍니다. QR을 읽지 못하면 동행복권 QR 링크를 붙여넣어도 돼요. 최종 당첨 여부는 동행복권 공식 확인을 기준으로 하세요."),
        ],
        "caution": [
            "로또 번호 생성기와 통계는 재미와 참고용 정보이며, 당첨을 보장하거나 확률을 높여 주지 않습니다.",
            "복권 구매는 만 19세 미만 불가 등 법령과 동행복권 약관을 따라야 하며, 과도한 구매는 가정에 부담이 될 수 있어요.",
            "당첨 번호·배출점·통계는 동행복권 공식 데이터를 기준으로 하지만 일시적인 지연이 있을 수 있으니 최종 확인은 동행복권에서 해 주세요.",
        ],
        "app_name": "마켓라이브 로또 번호 뽑기",
        "app_desc": "1~45번 동행복권 공식 5색 공으로 6개+보너스 번호를 뽑는 무료 로또 번호 생성기. 고정수·제외수, 최신 회차 당첨 번호와 1·2등 배출점, 최다·최장 미출현 통계, QR 당첨 확인 제공.",
        "category": "UtilitiesApplication",
        "feature_list": [
            "무료 로또 번호 생성기 — 1~45번 중 6개+보너스 번호",
            "고정수 최대 3개·제외수 최대 10개",
            "동행복권 기준 최신 회차 당첨 번호·지난 회차 조회",
            "1·2등 배출점(명당) 정보",
            "번호별 최다 출현 HOT·최장 미출현 COLD 통계",
            "로또 용지 QR 당첨 확인",
        ],
    },
    "kimp": {
        "crumb": "김치프리미엄 · 김프 계산기",
        "title": "김치프리미엄 실시간 · 김프 계산기 (비트코인) | 마켓라이브",
        "desc": "업비트 비트코인 원화 가격과 해외 달러 가격, 원/달러 환율로 김치프리미엄(김프)을 실시간으로 확인하고 직접 계산해 보세요. 김프·역프의 뜻과 공식, 업비트·바이낸스 시세 차이까지 무료로 안내합니다.",
        "og_title": "김치프리미엄 실시간 · 김프 계산기 | 마켓라이브",
        "og_desc": "업비트 BTC 원화가 ÷ 원/달러 ÷ 해외 달러가 − 1. 김프·역프를 실시간 카드와 계산기로 무료로 확인하세요.",
        "h1": '김치프리미엄 <span class="ac">실시간</span><span class="h1s">김프 계산기 · 업비트·바이낸스 비트코인 김프 한눈에</span>',
        "eyebrow": "💰 무료 도구 · 로그인 없음 · 실시간 자동 갱신",
        "lead": "같은 비트코인이라도 한국 거래소(업비트)의 원화 가격과 해외 거래소의 달러 가격은 서로 다를 수 있어요. 환율로 환산했을 때 <b>국내 가격이 해외보다 얼마나 비싼지</b>를 나타내는 비율이 <b>김치프리미엄(김프)</b>이에요. 마켓라이브에서 실시간 값과 직접 계산하는 김프 계산기를 모두 무료로 써 보세요.",
        "chips": ["무료 · 0원", "업비트 BTC 기준", "원/달러 환율 반영", "직접 계산하는 계산기"],
        "cta_href": "/?nav=home",
        "cta_note": "마켓라이브 홈 4층의 💰 김치프리미엄 카드에서 실시간 값을 확인해요.",
        "mock": kimp_mock,
        "features": [
            ("💰", "실시간 김치프리미엄 카드", "홈 4층의 김치프리미엄 카드가 <b>업비트 BTC 원화가 ÷ 원/달러 환율 ÷ 해외 BTC 달러가 − 1</b> 공식으로 계산한 값을 보여 줘요. 값이 바뀌면 카드도 함께 갱신돼요."),
            ("🧮", "김프 계산기 (이 페이지에서 바로)", "내가 본 가격을 넣으면 <b>김프·역프</b>를 즉시 계산해 드려요. 아래 계산기에 업비트 원화가, 해외 달러가, 환율을 넣어 보세요. 숫자는 브라우저에서만 계산되고 서버로 보내지 않아요."),
            ("🌐", "업비트·해외 시세·환율 한 화면", "업비트 원화마켓 코인 목록에서 달러 가격을 함께 보고, <b>24시간 해외가(크립토)</b> 40종으로 주말에도 움직이는 해외 가격을 확인할 수 있어요."),
            ("🧭", "이상값 자동 제외", "교차 가격이나 페그가 크게 어긋나 정상 시세가 아닌 것으로 판단된 코인은 순위·김프 계산에서 자동으로 빼고 안내해요."),
        ],
        "extra": """
<div class="calc" id="calc">
  <b style="font-size:15px;color:#fff">🧮 김프 계산기 — 내가 본 숫자로 직접 계산해 보기</b>
  <p class="sub" style="margin-top:5px;font-size:13px">업비트 원화 가격, 해외 달러 가격, 원/달러 환율을 넣어 보세요. 입력한 값은 이 브라우저에서만 계산되며 어디로도 전송되지 않아요.</p>
  <div class="calc-grid">
    <div><label for="kimpKrw">업비트 BTC 원화 가격 (원)</label><input id="kimpKrw" type="text" inputmode="numeric" value="140,000,000" autocomplete="off" aria-describedby="kimpFormula" /></div>
    <div><label for="kimpUsd">해외 BTC 달러 가격 ($)</label><input id="kimpUsd" type="text" inputmode="decimal" value="95,000" autocomplete="off" /></div>
    <div><label for="kimpFx">원/달러 환율 (원)</label><input id="kimpFx" type="text" inputmode="decimal" value="1,400" autocomplete="off" /></div>
  </div>
  <div class="calc-out" aria-live="polite"><b id="kimpOut">+5.26%</b><span id="kimpOutMsg">국내 가격이 해외보다 5.26% 비싸요 (김프).</span></div>
  <div class="calc-btns">
    <button type="button" id="kimpReset">예시 숫자로 되돌리기</button>
  </div>
  <p class="calc-formula" id="kimpFormula">계산 공식: (업비트 원화가 ÷ 원/달러 환율 ÷ 해외 달러가 − 1) × 100 · 기본값은 설명용 예시 숫자이며 실제 시세가 아니에요.</p>
</div>
<script>
(function(){
  var krw = document.getElementById('kimpKrw'), usd = document.getElementById('kimpUsd'), fx = document.getElementById('kimpFx');
  var out = document.getElementById('kimpOut'), msg = document.getElementById('kimpOutMsg'), reset = document.getElementById('kimpReset');
  if (!krw || !usd || !fx || !out || !msg) return;
  function num(el){ var v = String(el.value || '').replace(/,/g, '').replace(/[^0-9.]/g, ''); var n = parseFloat(v); return isFinite(n) ? n : NaN; }
  function fmt(el){ var raw = String(el.value || '').replace(/,/g, '').replace(/[^0-9.]/g, ''); if (!raw) { el.value = ''; return; } var p = raw.split('.'); p[0] = p[0].replace(/\\B(?=(\\d{3})+(?!\\d))/g, ','); el.value = p.join('.'); }
  function calc(){
    var a = num(krw), b = num(usd), c = num(fx);
    if (!(a > 0 && b > 0 && c > 0)) { out.textContent = '–'; out.classList.remove('neg'); msg.textContent = '세 칸에 0보다 큰 숫자를 모두 넣어 주세요.'; return; }
    var p = (a / c / b - 1) * 100;
    var sign = p > 0 ? '+' : '';
    out.textContent = sign + p.toFixed(2) + '%';
    out.classList.toggle('neg', p < 0);
    if (Math.abs(p) < 0.005) msg.textContent = '국내 가격과 해외 환산 가격이 거의 같아요 (0% 부근).';
    else if (p > 0) msg.textContent = '국내 가격이 해외보다 ' + p.toFixed(2) + '% 비싸요 (김프).';
    else msg.textContent = '국내 가격이 해외보다 ' + Math.abs(p).toFixed(2) + '% 싸요 (역프).';
  }
  [krw, usd, fx].forEach(function(el){
    el.addEventListener('input', function(){ fmt(el); calc(); });
  });
  reset.addEventListener('click', function(){ krw.value = '140,000,000'; usd.value = '95,000'; fx.value = '1,400'; calc(); });
  calc();
})();
</script>""",
        "extra_after": "features",
        "steps": [
            ("마켓라이브 홈에서 💰 김치프리미엄 카드 확인", "위 버튼으로 마켓라이브 홈을 열면 4층에 <b>김치프리미엄</b> 카드가 있어요. 실시간 값과 기준 시각을 볼 수 있어요."),
            ("이 페이지 계산기로 직접 계산", "업비트 원화가, 해외 달러가, 환율을 알고 있으면 위 <b>김프 계산기</b>에 넣어 바로 확인하세요."),
            ("업비트 시세·24시간 해외가와 함께 보기", "시장 탭 암호화폐에서 업비트 원화 시세와 달러 병기 가격을, 홈 4층 <b>24시간 해외가(크립토)</b>에서 주말 해외 가격을 확인할 수 있어요."),
            ("과열 신호인지 냉정하게 판단", "김프가 높다고 무조건 오르거나 내리는 것이 아니에요. 환율·거래소 유동성·수수료·송금 제약 등 여러 요인을 함께 보고 참고 지표로만 활용하세요."),
        ],
        "terms": [
            ("김치프리미엄 (김프)", "(업비트 원화가 ÷ 원/달러 환율 ÷ 해외 달러가 − 1) × 100으로 계산한 비율이에요. 예를 들어 업비트 1억 4,000만 원, 해외 $95,000, 환율 1,400원이면 140,000,000 ÷ 1,400 ÷ 95,000 − 1 = +5.26%예요."),
            ("역프 (마이너스 김프)", "같은 공식의 결과가 0%보다 낮아 국내 가격이 해외 환산 가격보다 싼 상태를 흔히 '역프'라고 불러요."),
            ("원/달러 환율", "달러 가격을 원화로 바꿀 때 쓰는 기준이에요. 마켓라이브는 CNBC의 원/달러(USD/KRW) 시세를 사용해요. 환율이 움직이면 김프도 함께 달라져요."),
            ("업비트 · 바이낸스 · 코인베이스", "사람들이 김프를 볼 때 흔히 업비트와 바이낸스를 비교하지만, 거래소마다 시세·수수료·원화 환산 시점이 달라 값이 조금씩 달라질 수 있어요. 마켓라이브는 업비트 원화가와 해외 달러 시세(코인베이스·야후), 원/달러 환율로 계산해요."),
            ("교차 가격 · 이상값 제외", "오더북이 얇거나 일시적으로 비정상 호가가 찍힌 코인은 계산에서 빠질 수 있어요. 마켓라이브는 교차 가격·페그가 크게 어긋난 시세를 자동으로 제외하고 안내해요."),
            ("스테이블코인 페그", "USDT·USDC 같은 스테이블코인은 1달러에 붙도록 설계됐지만, 국내에서는 1달러와 다르게 거래될 때가 있어요. 이 괴리가 크면 김프 해석에 주의가 필요해요."),
        ],
        "faqs": [
            ("김치프리미엄(김프)은 어떻게 계산하나요?", "김프(%) = (업비트 비트코인 원화 가격 ÷ 원/달러 환율 ÷ 해외 비트코인 달러 가격 − 1) × 100입니다. 예를 들어 업비트 1억 4,000만 원, 해외 $95,000, 환율 1,400원이면 140,000,000 ÷ 1,400 ÷ 95,000 − 1 = +5.26%가 됩니다."),
            ("김프가 높으면 위험한가요?", "높은 김프는 국내 가격이 해외보다 비싸다는 뜻으로 과열 신호로 볼 수 있지만, 항상 하락을 의미하지는 않아요. 환율·거래소 유동성·수수료·송금 제약 등 여러 요인이 작용하므로 단독 매매 신호로 쓰지 말고 참고 지표로 보세요."),
            ("업비트와 바이낸스 가격을 비교하면 어떻게 되나요?", "거래소마다 시세, 수수료, 원화 환산 시점이 달라 값이 조금씩 다를 수 있습니다. 마켓라이브는 업비트 원화가, 해외 달러 시세(코인베이스·야후), CNBC 원/달러 환율을 기준으로 김프를 계산하고, 이 페이지의 계산기로 어떤 숫자든 직접 대입해 계산할 수 있어요."),
            ("마켓라이브 김치프리미엄과 계산기는 무료인가요?", "네. 회원가입·로그인·앱 설치 없이 무료로 사용할 수 있습니다. 실시간 김치프리미엄 카드는 마켓라이브 홈에서, 김프 계산기는 이 페이지에서 바로 쓸 수 있어요."),
        ],
        "caution": [
            "김프·역프는 참고용 지표이며 투자 권유나 매매 신호가 아닙니다. 투자 판단과 결과의 책임은 본인에게 있어요.",
            "마켓라이브의 김프는 업비트 BTC 원화가, 해외 BTC 달러가(코인베이스·야후), CNBC 원/달러 환율을 기준으로 계산하며 거래소·시각·환율에 따라 실제 체결 가격과 다를 수 있어요.",
            "코인을 실제로 사고팔거나 다른 거래소로 옮길 때는 수수료·환전 스프레드·세금·송금 제약이 발생해 계산상 김프와 실현 수익이 달라질 수 있습니다.",
        ],
        "app_name": "마켓라이브 김치프리미엄 (김프)",
        "app_desc": "업비트 BTC 원화가와 해외 달러 시세, 원/달러 환율로 김치프리미엄(김프)을 실시간 계산해 보여 주는 무료 도구. 김프·역프 확인과 직접 계산까지 로그인 없이 이용.",
        "category": "FinanceApplication",
        "feature_list": [
            "실시간 김치프리미엄(김프) — 업비트 BTC 원화가·해외 달러가·원/달러 환율",
            "김프·역프 계산기 페이지 내 제공",
            "업비트 원화마켓 코인 시세와 달러 가격 병기",
            "24시간 해외가(크립토) 40종",
            "교차 가격·페그 이상값 자동 제외",
        ],
    },
    "liquidation": {
        "crumb": "코인 청산맵",
        "title": "코인 청산맵 · 비트코인 청산 히트맵 실시간 | 마켓라이브",
        "desc": "비트코인(BTC)·이더리움(ETH) 선물 청산이 몰릴 가격대를 시간축과 함께 보는 코인 청산맵. 5분부터 월봉까지 9종 기간, 거래소 종합 추정 히트맵과 실청산·롱숏비율을 무료로 확인하세요.",
        "og_title": "코인 청산맵 · 비트코인 청산 히트맵 실시간 | 마켓라이브",
        "og_desc": "BTC·ETH 선물 청산이 몰릴 자리를 시간×가격 히트맵으로. 실청산·롱숏비율·미결제약정까지 무료로.",
        "h1": '코인 <span class="ac">청산맵</span><span class="h1s">비트코인 청산 히트맵 · 선물 청산 지도 실시간</span>',
        "eyebrow": "💥 무료 도구 · 회원가입 없음 · BTC·ETH",
        "lead": "레버리지로 빌려서 산 사람은 가격이 반대로 움직이면 증거금이 부족해 강제로 팔리게 돼요. 이 <b>강제 청산(청산)</b>이 어느 가격대에 몰려 있는지 시간축과 함께 지도로 그린 것이 <b>코인 청산맵(청산 히트맵)</b>이에요. 가격이 청산 물량이 쌓인 띠에 닿으면 급하게 움직일 수 있어 참고 지표로 많이 봐요.",
        "chips": ["무료 · 0원", "BTC · ETH 무기한 선물", "9종 기간", "실청산 피드"],
        "cta_href": "/?nav=market&cat=coin",
        "cta_note": "마켓라이브 시장 탭 → 암호화폐 상단의 💥 거래소 종합 청산맵에서 볼 수 있어요.",
        "mock": liquidation_mock,
        "features": [
            ("💥", "거래소 종합 청산 히트맵", "BTC·ETH 무기한 선물을 OKX·Gate·Bitget 캔들 거래대금으로 합산하고, 레버리지(3~100×)와 유지증거금 0.5% 가정을 적용해 <b>시간 × 가격(96구간)</b> 청산 추정량을 히트맵으로 그려요. 밝은 띠일수록 추정 청산 물량이 많아요."),
            ("⏱", "5분부터 월봉까지 9종 기간", "<b>5분 · 15분 · 1시간 · 24시간 · 3일 · 7일 · 일봉 · 주봉 · 월봉</b>으로 시야를 바꿔 단기 급등락과 중기 청산 구간을 모두 볼 수 있어요. 확대·축소와 크로스헤어 툴팁도 지원해요."),
            ("🧾", "실제 강제청산 피드 · 롱숏비율", "Binance·Bybit·OKX·Bitget의 <b>실제 청산</b> 데이터로 1시간·4시간·24시간 요약과 최근 청산 내역을 보여 주고, OKX 5분 롱숏비율과 Bitget·OKX 미결제약정(OI)도 함께 볼 수 있어요."),
            ("📷", "청산 히트맵 캡처 카드", "현재 선택한 코인·기간·가격·통계와 히트맵을 1080px 다크&골드 공유 카드로 만들어 캡처·공유할 수 있어요."),
        ],
        "steps": [
            ("시장 탭 → 암호화폐로 이동", "위 버튼으로 <b>시장 탭의 암호화폐</b>를 열면 목록 위쪽에 <b>💥 거래소 종합 청산맵</b>이 있어요. 홈 4층의 💥 청산 히트맵 바로가기 버튼으로도 들어올 수 있어요."),
            ("BTC · ETH와 기간 선택", "BTC와 ETH 중 하나를 고르고 5분~월봉 9종 기간 중 지금 보고 싶은 시야를 선택해요."),
            ("밝은 띠와 현재가를 대조", "청산 추정 물량이 쌓인 밝은 띠와 현재가를 비교해요. 왼쪽은 <b>이미 지나간 과거 물량(청산됨)</b>, 맨 오른쪽이 <b>지금 남은 물량</b>이에요."),
            ("실청산 · 롱숏비율 · OI와 함께 해석", "실제 청산 요약과 롱숏비율, 미결제약정 변화를 함께 보며 과열·쏠림을 판단해요. 청산맵은 참고 지표이지 매매 신호가 아니에요."),
        ],
        "terms": [
            ("강제 청산 (청산)", "선물·무기한 거래에서 가격이 반대로 움직여 증거금이 유지 기준 아래로 떨어지면, 거래소가 그 포지션을 강제로 닫는 것이에요. 레버리지가 높을수록 조금만 반대로 움직여도 청산돼요."),
            ("청산맵 · 청산 히트맵", "청산이 몰릴 가격대를 시간축과 함께 색으로 표시한 지도예요. 밝은 띠에 가격이 닿으면 청산 주문이 쏟아져 가격이 급하게 움직일 수 있어요."),
            ("레버리지 · 유지증거금", "레버리지는 적은 증거금으로 더 큰 포지션을 잡는 배수예요(예: 10×는 가격 10% 변동이 증거금 100% 손익). 유지증거금은 포지션을 유지하기 위해 남아 있어야 하는 최소 증거금이에요."),
            ("실청산 vs 추정 청산", "실청산은 거래소에서 실제로 강제 청산된 거래예요. 추정 청산은 캔들 거래대금 등으로 '이 가격대에 청산이 쌓였을 것'이라고 계산한 모델 값이에요."),
            ("미결제약정 (OI)", "아직 청산되지 않고 열려 있는 선물 포지션의 총량이에요. 가격과 OI 변화를 함께 보면 신규 진입·숏커버링·롱 청산 같은 흐름을 추정할 수 있어요."),
            ("롱숏비율", "롱(상승 베팅)과 숏(하락 베팅) 포지션의 비율이에요. 한쪽으로 크게 쏠리면 청산이 몰릴 수 있어요."),
        ],
        "faqs": [
            ("코인 청산맵은 어떻게 보나요?", "마켓라이브의 시장 탭 → 암호화폐 상단에서 거래소 종합 청산맵을 열고 BTC/ETH와 기간(5분~월봉 9종)을 고릅니다. 시간은 가로축, 가격은 세로축이고, 밝은 띠일수록 청산 추정 물량이 많은 가격대입니다. 현재가와 밝은 띠의 위치를 비교해 보세요."),
            ("청산맵은 얼마나 정확한가요?", "청산맵은 거래대금 합산에 레버리지 가중치(3~100×)와 유지증거금 0.5% 가정을 적용하고 실제 강제청산 데이터로 보정한 추정치입니다. 개별 포지션의 실제 청산가나 규모와 다를 수 있고, 거래소·시간대에 따라 달라지므로 참고용으로만 봐 주세요."),
            ("코인 청산맵은 무료인가요? 어떤 거래소 데이터를 쓰나요?", "네. 회원가입·로그인 없이 무료입니다. 추정 모델은 OKX·Gate·Bitget 무기한 선물 캔들, 실청산은 Binance·Bybit·OKX·Bitget, 롱숏비율은 OKX, 미결제약정은 Bitget·OKX 데이터를 사용합니다."),
            ("청산맵을 보고 매매하면 되나요?", "아니요. 청산 물량이 몰린 쪽으로 가격이 끌리는 경우가 있다고 알려져 있지만 항상 맞는 것은 아니며 투자 권유가 아닙니다. 왼쪽의 지나간 띠는 이미 청산된 물량이므로 현재 남은 물량(맨 오른쪽)을 주로 봐야 하고, 레버리지 거래는 원금 전부를 잃을 수 있어요."),
        ],
        "caution": [
            "청산맵의 청산 구간은 추정 모델에 실제 강제청산으로 보정한 참고용 추정치이며 실제 청산 규모와 다를 수 있습니다.",
            "선물·레버리지 거래는 가격이 조금만 반대로 움직여도 강제 청산으로 원금 전부를 잃을 수 있습니다. 5배 이상 레버리지는 특히 위험해요.",
            "마켓라이브의 모든 차트와 수치는 참고용 정보이며 투자 권유가 아닙니다. 투자 판단과 결과의 책임은 본인에게 있어요.",
        ],
        "app_name": "마켓라이브 코인 청산맵 (청산 히트맵)",
        "app_desc": "비트코인(BTC)·이더리움(ETH) 무기한 선물의 청산이 몰릴 가격대를 시간×가격 히트맵으로 보여 주는 무료 코인 청산맵. 9종 기간, 실청산 피드, 롱숏비율, 미결제약정 제공.",
        "category": "FinanceApplication",
        "feature_list": [
            "BTC·ETH 거래소 종합 청산 히트맵 (시간×가격 96구간)",
            "5분·15분·1시간·24시간·3일·7일·일봉·주봉·월봉 9종 기간",
            "Binance·Bybit·OKX·Bitget 실청산 피드와 1h·4h·24h 요약",
            "OKX 5분 롱숏비율 · Bitget·OKX 미결제약정",
            "청산 히트맵 1080px 캡처 공유 카드",
        ],
    },
    "night-futures": {
        "crumb": "코스피200 야간선물 · 나스닥 선물추종",
        "title": "코스피200 야간선물 · 나스닥 선물추종 실시간 시세 | 마켓라이브",
        "desc": "코스피200 야간선물(야선)과 나스닥100·S&P500·다우 선물, 해외선물 실시간 시세를 한 화면에서. 18:00~06:00 야간 세션 흐름과 주간 마감 대비 등락을 무료로 확인하세요.",
        "og_title": "코스피200 야간선물 · 나스닥 선물추종 실시간 시세 | 마켓라이브",
        "og_desc": "코스피200 야간선물(18:00~06:00)과 나스닥·S&P500·다우 선물, 해외선물 실시간 시세를 무료로.",
        "h1": '코스피200 <span class="ac">야간선물</span><span class="h1s">나스닥 선물추종 · 해외선물 실시간 시세</span>',
        "eyebrow": "🌙 무료 도구 · 로그인 없음 · 18:00~06:00 야간 세션",
        "lead": "한국 정규장이 닫힌 저녁부터 다음 날 새벽까지, <b>코스피200 야간선물(야선)</b>과 미국 지수 선물이 밤사이 시장의 공기를 먼저 보여 줘요. 마켓라이브에서는 코스피200 선물의 주간·야간 시세와 <b>나스닥100·S&P500·다우 선물</b>, 해외선물·환율·원자재를 한 화면에서 무료로 볼 수 있어요.",
        "chips": ["무료 · 0원", "KRX 야간 18:00~06:00", "CME 선물 · 선물추종(CFD) 구분", "AI 시황 리포트"],
        "cta_href": "/?nav=market&cat=fut",
        "cta_note": "마켓라이브 시장 탭 → 선물에서 🌙 야간 버튼을 누르면 야간 세션 시세를 볼 수 있어요.",
        "mock": night_futures_mock,
        "features": [
            ("🌙", "코스피200 야간선물(야선) 실시간", "한국거래소(KRX) 파생상품시장 야간 세션은 <b>18:00~익일 06:00</b>이에요. 선물 탭의 <b>주간 / 야간 / 전체</b> 전환으로 야간 흐름을 보고, 야간 마감가와 주간 마감가 배지로 기준을 구분해요."),
            ("📈", "나스닥100 · S&P500 · 다우 선물", "CME의 실제 나스닥100·S&P500·다우 선물과 함께 <b>선물추종 (CFD)</b> 호가를 구분해 표기해요. 지수·환율·원자재·채권 선물까지 폭넓게 볼 수 있어요."),
            ("🌡", "야간 미결제(ΔOI) 수급", "<b>18:00~06:00 KST</b> 동안 5분마다 누적되는 야간 미결제약정 변화(ΔOI)를 거래량과 함께 보여 줘요. 신규 롱 유입·숏커버링·신규 숏 유입·롱 청산 4국면으로 판정해요."),
            ("📰", "시황 리포트·뉴스·경제 일정", "국장·미장 8타임 AI 시황 리포트와 실시간 속보, 경제지표 캘린더를 함께 봐서 야간 움직임의 이유를 확인할 수 있어요."),
        ],
        "steps": [
            ("시장 탭 → 선물로 이동", "위 버튼으로 <b>시장 탭의 선물</b>을 열면 코스피200 선물과 해외 선물 목록이 나와요."),
            ("🌙 야간 18:00~06:00 버튼 누르기", "목록 위의 <b>주간 / 야간 18:00~06:00 / 전체</b> 버튼으로 보고 싶은 구간을 골라요."),
            ("행을 눌러 차트와 마감 배지 확인", "종목을 누르면 분봉부터 년봉까지 차트가 열리고, 국내선물은 <b>야간 마감 / 주간 마감</b> 배지와 등락률을 보여 줘요. 등락률은 직전 주간 마감 대비 기준이에요."),
            ("홈 글로벌 마켓에서 요약 확인", "마켓라이브 홈 1층의 🌐 글로벌 마켓 티커에서 주요 지수·선물을 한눈에 볼 수 있어요."),
        ],
        "terms": [
            ("야간선물 (야선)", "한국거래소 파생상품시장이 정규장 종료 후 여는 야간 거래예요. 코스피200 선물·미니 코스피200 선물·코스닥150 선물·옵션, 미국달러·국채 선물 등이 거래되고 시간은 18:00~익일 06:00(2025년 6월 자체 야간거래 도입)이에요."),
            ("코스피200 선물", "유가증권시장 200개 종목으로 만든 코스피200 지수를 기초자산으로 하는 주가지수 선물이에요. 정규 거래시간은 08:45~15:45, 야간은 18:00~06:00이에요."),
            ("선물추종 (CFD)", "실제 CME 선물이 아니라 현물 지수 등을 기초로 호가가 움직이는 차액결제(CFD) 상품이에요. 마켓라이브는 초보자가 헷갈리지 않도록 '선물추종 (CFD)'라고 분명히 표기해요."),
            ("미결제약정 (OI) · ΔOI", "OI는 아직 청산되지 않은 선물 포지션 총량, ΔOI는 일정 시간 동안의 OI 변화량이에요. 가격과 함께 보면 포지션이 새로 쌓이는지 빠지는지 가늠할 수 있어요."),
            ("주간 마감 기준 등락률", "야간 시간대 등락률은 직전 주간 정규장 마감 가격과 비교한 값이에요. 야간에 오르면 다음 날 주간장이 강하게 출발할 가능성이 있지만 항상 그런 것은 아니에요."),
            ("거래일 · 휴장일 기준", "KRX 야간거래 거래일은 종료 시점 날짜(T+1) 기준이고, 휴장일은 야간거래 개시 시점 날짜로 판단해요. 주말·공휴일에 시작하는 야간거래는 열리지 않아요."),
        ],
        "faqs": [
            ("코스피200 야간선물은 언제 거래하나요?", "한국거래소 파생상품시장 야간거래는 평일 17:50 호가접수 후 18:00에 시작해 다음 날 06:00에 끝납니다(2025년 6월 자체 야간거래 도입). 주말·공휴일 등 야간거래 개시 시점이 휴장일이면 열리지 않고, 마켓라이브는 이 시간에 맞춰 야간 시세와 직전 야간 마감가를 보여 줍니다."),
            ("나스닥 선물추종과 나스닥 선물은 무엇이 다른가요?", "나스닥100 선물은 CME에서 거래되는 실제 선물이고, 선물추종(CFD)은 현물 지수 등을 기초로 호가가 움직이는 차액결제 상품입니다. 마켓라이브는 CME 실제 선물과 선물추종(CFD)을 구분해 '선물추종 (CFD)'라고 표기하니 행 옆 배지를 확인하세요."),
            ("야간선물 시세는 무료로 볼 수 있나요?", "네. 코스피200 야간선물과 나스닥·S&P500·다우 선물, 해외선물·환율·원자재 시세는 회원가입·로그인·앱 설치 없이 마켓라이브에서 무료로 볼 수 있습니다."),
            ("야간선물 등락률은 무엇과 비교한 값인가요?", "야간 시간대 국내선물의 등락률은 직전 주간 정규장 마감 가격과 비교한 값입니다. 화면의 '야간 마감' 또는 '주간 마감' 배지와 함께 기준을 확인해 주세요. 야간 흐름이 다음 날 주간장 방향을 보장하지는 않습니다."),
        ],
        "caution": [
            "선물·CFD 거래는 레버리지로 인해 손실이 커질 수 있으며, 표시된 선물추종(CFD)은 실제 CME 선물과 호가·만기가 다릅니다.",
            "야간선물은 유동성이 주간보다 낮아 급변동·호가 공백이 생길 수 있고, 표시 시세는 지연될 수 있습니다.",
            "마켓라이브의 시세와 리포트는 참고용 정보이며 투자 권유가 아닙니다. 투자 판단과 결과의 책임은 본인에게 있어요.",
        ],
        "app_name": "마켓라이브 야간선물 · 해외선물 실시간 시세",
        "app_desc": "코스피200 야간선물(18:00~06:00)과 나스닥100·S&P500·다우 선물, 해외선물·환율·원자재 실시간 시세를 한 화면에서 보는 무료 도구. 야간 미결제(ΔOI) 수급과 선물추종(CFD) 구분 표기 제공.",
        "category": "FinanceApplication",
        "feature_list": [
            "코스피200 야간선물(야선) 18:00~06:00 실시간 시세",
            "나스닥100·S&P500·다우 선물 등 해외 지수 선물",
            "주간 / 야간 / 전체 차트 전환과 야간·주간 마감 배지",
            "선물 야간 미결제(ΔOI) 수급 5분 누적",
            "선물추종(CFD)과 CME 실물 선물 구분 표기",
            "AI 시황 리포트·경제 일정·속보",
        ],
    },
    "paper-trade": {
        "crumb": "무료 주식·코인 선물 모의투자",
        "title": "무료 주식 모의투자 · 코인 선물 모의투자 (로그인 없음) | 마켓라이브",
        "desc": "1억 원 가상머니로 국장·미장 주식과 업비트 코인 선물을 연습하는 무료 모의투자. 로그인 없이 시장가·지정가 주문, 코인 1~20배 레버리지, 예상 청산가, 성적표 공유까지 무료로 이용하세요.",
        "og_title": "무료 주식 모의투자 · 코인 선물 모의투자 (로그인 없음) | 마켓라이브",
        "og_desc": "1억 가상머니로 국장·미장 주식과 코인 선물을 실시간 시세로 연습. 로그인 없음, 브라우저에만 저장.",
        "h1": '무료 <span class="ac">모의투자</span><span class="h1s">주식·코인 선물 모의투자 — 로그인 없이 1억으로</span>',
        "eyebrow": "🎮 무료 도구 · 로그인 없음 · 1억 가상머니",
        "lead": "마켓라이브 <b>통합 모의투자</b>는 1억 원 가상머니로 국내·미국 주식과 코인 선물을 실제 시세로 연습하는 무료 도구예요. 회원가입·로그인·앱 설치 없는 <b>로그인 없는 모의투자</b>로 바로 시작하고, 계좌는 <b>내 브라우저에만</b> 저장돼요. 하루 1번 1억 원 무료 리필로 부담 없이 다시 도전할 수 있어요.",
        "chips": ["무료 · 0원", "로그인 없음", "1억 가상머니", "하루 1회 무료 리필"],
        "cta_href": "/?nav=extra",
        "cta_note": "마켓라이브 하단 「개미놀이터」 탭 → 🎮 통합 모의투자에서 바로 시작해요.",
        "mock": paper_trade_mock,
        "features": [
            ("💰", "1억 원 가상머니 · 하루 1회 리필", "기본 시드 100,000,000원. 하루 한 번 <b>무료 리필</b>로 계좌를 1억 원으로 되돌릴 수 있어요(보유 포지션·거래 기록 정리)."),
            ("🇰🇷🇺🇸", "주식 모의투자 — 국장·미장 현물 1×", "국장 4,345종과 미장 종목을 코드·초성·이름으로 검색해 <b>매수/매도</b>해요. <b>시장가·지정가</b> 주문, 미체결 주문, 25%·50%·75%·전액 버튼을 지원하고 미장은 원/달러 환율을 반영해 원화 잔고로 계산해요."),
            ("🪙", "코인 선물 모의투자 — 1×~20×", "BTC·ETH·SOL·XRP·DOGE와 업비트 원화마켓 300여 종을 <b>롱(상승)/숏(하락)</b>으로 연습해요. 레버리지 1~20배 <b>격리 마진</b>과 <b>예상 청산가 자동 계산</b>, 실시간 가격 기준 강제 청산까지 실제와 같은 흐름으로 체험해요."),
            ("📈", "차트 · 지정가 · 성적표 공유", "10종 타임프레임 캔들 차트와 십자가 툴팁(지정가 자동 입력), 자산 비중·누적 수익 곡선, 거래 성적표 통계(승률·최고 수익·최대 손실)를 제공해요. 내 성적표를 <b>1080×1350 공유 카드</b>로 만들 수 있어요."),
            ("🔒", "로그인 없음 · 내 기기에만 저장", "계좌·거래 내역·관심 종목은 브라우저 저장소(localStorage)에만 저장되고 서버로 보내지 않아요. 회원가입·로그인·개인정보 입력이 필요 없어요."),
        ],
        "steps": [
            ("개미놀이터 탭에서 통합 모의투자 열기", "위 버튼으로 마켓라이브 <b>개미놀이터</b> 탭을 열고 <b>통합 모의투자</b>를 누르면 1억 원 계좌가 자동으로 만들어져요."),
            ("종목 검색 — 국장·미장·코인", "🔍 종목 검색에서 국장(4,345종), 미장(티커·영문명), 코인(업비트 307종)을 찾아 선택해요."),
            ("주문 — 시장가/지정가, 롱/숏, 레버리지", "주식은 현물 1× 매수·매도, 코인은 롱·숏과 레버리지(1×~20×)를 고르고 수량·금액을 넣어 주문해요. 지정가 주문은 현재가가 조건에 닿으면 자동 체결돼요."),
            ("내 계좌·성적표 확인", "총 평가손익·수익률·자산 비중·누적 수익 곡선과 최근 거래 내역을 보고, 성적표 공유 카드를 만들어 저장할 수 있어요."),
        ],
        "terms": [
            ("모의투자", "실제 돈 대신 가상머니로 실제 시세를 따라 매매를 연습하는 것이에요. 수수료·세금·슬리피지가 실제와 완전히 같지는 않아요."),
            ("레버리지 (1×~20×)", "적은 증거금으로 그 배수만큼 큰 포지션을 잡는 것이에요. 10배면 가격이 10% 반대로 움직일 때 증거금 전부를 잃을 수 있어요. 마켓라이브 모의투자에서는 코인만 1×~20×를 지원하고 주식은 현물 1×예요."),
            ("격리 마진 · 예상 청산가", "격리 마진은 포지션마다 증거금을 따로 묶어 두는 방식이에요. 이때 가격이 어느 수준에 닿으면 강제 청산되는지 자동으로 계산해 화면에 보여 줘요."),
            ("롱 · 숏", "롱은 가격 상승에, 숏은 가격 하락에 베팅하는 포지션이에요. 숏도 가격이 오르면 손실이 커져 청산될 수 있어요."),
            ("시장가 · 지정가", "시장가는 지금 바로 현재가로 체결, 지정가는 내가 정한 가격에 닿으면 체결되는 주문이에요. 미체결 주문은 대기 목록에서 취소할 수 있어요."),
            ("가상머니 리필", "하루 1회 무료로 계좌를 1억 원으로 되돌리는 기능이에요. 보유 포지션과 거래 기록이 정리돼요."),
        ],
        "faqs": [
            ("무료 주식 모의투자는 로그인 없이 쓸 수 있나요?", "네. 회원가입·로그인·앱 설치 없이 마켓라이브의 개미놀이터 탭에서 통합 모의투자를 바로 열 수 있습니다. 계좌와 거래 기록은 내 브라우저(localStorage)에만 저장돼요."),
            ("코인 선물 모의투자 레버리지는 최대 몇 배인가요?", "코인은 1×부터 20×까지 선택할 수 있고, 5× 이상은 위험 경고가 표시됩니다. 레버리지가 높으면 가격이 조금만 반대로 움직여도 강제 청산될 수 있어요. 주식은 현물 1× 전용으로 레버리지가 없습니다."),
            ("모의투자 계좌와 기록은 어디에 저장되나요?", "내 기기의 브라우저 저장소에만 저장되며 서버로 보내지 않습니다. 브라우저 데이터를 지우거나 다른 기기·브라우저로 열면 계좌가 새로 시작돼요. 하루 1회 1억 원 무료 리필로 다시 연습할 수 있습니다."),
            ("모의투자도 실제 시세로 체결되나요?", "네. 국장 주식은 네이버, 미장 주식은 Yahoo, 코인은 업비트 시세를 사용하고, 지정가 주문은 현재가가 지정가에 닿으면 체결됩니다. 다만 실제 거래 수수료·세금·슬리피지는 반영하지 않은 연습용이에요."),
        ],
        "caution": [
            "통합 모의투자는 실제 돈이 오가지 않는 연습용 도구이며, 미래의 투자 수익을 보장하지 않습니다.",
            "실제 거래에서는 수수료·세금·환율·슬리피지가 발생해 모의투자 결과와 달라질 수 있습니다.",
            "레버리지·선물 거래는 원금 전액을 잃을 수 있으니 실제 투자 전 충분히 연습하고 신중하게 판단해 주세요. 투자 권유가 아닙니다.",
        ],
        "app_name": "마켓라이브 통합 모의투자",
        "app_desc": "1억 원 가상머니로 국장·미장 주식과 업비트 코인 선물을 연습하는 무료 모의투자. 로그인 없음, 시장가·지정가 주문, 코인 1~20배 레버리지, 예상 청산가, 성적표 공유 카드 제공.",
        "category": "FinanceApplication",
        "feature_list": [
            "1억 원 가상머니 · 하루 1회 무료 리필",
            "국장 4,345종·미장 주식 현물 1× 모의투자",
            "업비트 코인 307종 선물 모의투자 (1×~20× 격리 마진)",
            "시장가·지정가 주문과 미체결 관리",
            "예상 청산가 자동 계산 · 실시간 강제 청산",
            "10종 타임프레임 차트 · 투자 성적표 공유 카드",
            "로그인 없음 · 브라우저에만 저장",
        ],
    },
    "heatmap": {
        "crumb": "국내주식 · 미국주식 히트맵",
        "title": "국내주식 히트맵 · 미국주식 히트맵 — 코스피·코스닥 섹터 | 마켓라이브",
        "desc": "국장·미장 주요 주식을 12개 섹터 사각형 타일로 한눈에 보는 무료 주식 히트맵. 타일 크기는 시가총액, 색은 등락률. 코스피·코스닥과 미국 섹터 히트맵을 로그인 없이 무료로 확인하세요.",
        "og_title": "국내주식 히트맵 · 미국주식 히트맵 | 마켓라이브",
        "og_desc": "코스피·코스닥·미국 주요 종목을 섹터별 타일로. 타일 크기 = 시가총액, 색 = 등락률. 무료 주식 히트맵.",
        "h1": '국내주식 <span class="ac">히트맵</span> · 미국주식 히트맵<span class="h1s">코스피·코스닥 섹터 히트맵 한눈에</span>',
        "eyebrow": "🗺️ 무료 도구 · 로그인 없음 · 국장·미장 전환",
        "lead": "오늘 시장에서 어느 섹터가 강하고 약한지, 큰 종목이 오르는지 내리는지 타일 색으로 3초 만에 읽는 <b>주식 히트맵(트리맵)</b>이에요. <b>국내주식 히트맵</b>과 <b>미국주식 히트맵</b>을 탭 한 번으로 전환하고, 타일 크기는 시가총액, 색은 등락률을 나타내요.",
        "chips": ["무료 · 0원", "국장·미장 전환", "최대 144종목", "한국식·미국식 색상"],
        "cta_href": "/?nav=home",
        "cta_note": "마켓라이브 홈 🌐 글로벌 마켓 오른쪽의 🗺️ 히트맵 버튼을 누르면 열려요.",
        "mock": heatmap_mock,
        "features": [
            ("🗺️", "Finviz 스타일 트리맵", "국장·미장 주요 종목을 <b>12개 섹터 × 최대 12종목 = 최대 144종목</b>으로 묶어 사각형 타일로 그려요. 타일 면적은 시가총액 기반(시총^0.55·섹터 상한 36%), 색은 등락률이에요."),
            ("🇰🇷🇺🇸", "국장 · 미장 전환 탭", "상단의 <b>🇰🇷 국장 | 🇺🇸 미장</b> 버튼으로 코스피·코스닥 주요 업종과 미국 주요 섹터를 번갈아 볼 수 있어요. 거래대금 상위 섹터를 기준으로 구성해요."),
            ("🎨", "미국식 · 한국식 색상 기준", "미국식(상승 초록·하락 빨강)과 한국식(상승 빨강·하락 파랑)을 토글할 수 있어요. 등락률 크기에 따라 3단계 농도로 표시하고, 선택한 색상 기준은 기억돼요."),
            ("👆", "타일 탭 → 상세 차트", "궁금한 종목 타일을 누르면 상세 차트 시트가 열려 분봉~년봉 차트와 수급·정보를 확인할 수 있어요. <b>📷 캡처</b>로 히트맵을 공유 카드로 저장할 수도 있어요."),
        ],
        "steps": [
            ("홈에서 🗺️ 히트맵 버튼 누르기", "위 버튼으로 마켓라이브 홈을 열고 🌐 글로벌 마켓 오른쪽의 <b>🗺️ 히트맵</b> 버튼을 누르거나, 시장 탭 주식의 히트맵 버튼으로 열어요."),
            ("🇰🇷 국장 / 🇺🇸 미장 선택", "보고 싶은 시장을 상단 탭에서 고릅니다. 국장은 코스피·코스닥 주요 업종, 미장은 미국 주요 섹터로 구성돼요."),
            ("색상 기준 고르기", "미국식(초록↑·빨강↓)과 한국식(빨강↑·파랑↓) 중 익숙한 기준을 선택해요."),
            ("타일을 눌러 종목 자세히 보기", "큰 면적으로 강하게 빨갛거나 파란 타일이 오늘 시장을 이끈 섹터·종목이에요. 탭하면 상세 차트로 이어져요."),
        ],
        "terms": [
            ("히트맵 (트리맵)", "여러 종목을 크기와 색이 다른 사각형 타일로 배치해 한 화면에서 시장 전체를 읽는 차트예요. '열지도'라는 뜻이지만 시각적으로 열이 아니라 등락 색으로 표시해요."),
            ("시가총액", "주가 × 상장 주식 수로 계산한 기업 가치예요. 히트맵에서는 타일의 면적이 대략 시가총액을 반영해, 큰 타일이 시장에 미치는 영향이 큰 종목이에요."),
            ("섹터 (업종)", "반도체·2차전지·은행·바이오처럼 비슷한 사업을 하는 종목을 묶은 분류예요. 섹터별로 색을 보면 오늘 어느 업종으로 자금이 몰리는지 보여요."),
            ("코스피 · 코스닥", "코스피는 유가증권시장 대형주 중심, 코스닥은 기술·중소형주 중심 시장이에요. 국내주식 히트맵은 두 시장의 주요 종목을 섹터별로 담아요."),
            ("한국식 · 미국식 색상", "한국 증시는 관행상 상승을 빨강, 하락을 파랑으로, 미국은 상승 초록, 하락 빨강으로 표시해요. 마켓라이브는 두 기준을 모두 제공하고 선택을 기억해요."),
            ("등락률 3단계 농도", "타일 색은 등락률 ±0.8%와 ±2.5%를 기준으로 3단계로 나눠, 움직임이 작은 종목과 큰 종목을 구분해요."),
        ],
        "faqs": [
            ("국내주식 히트맵은 어디서 보나요?", "마켓라이브 홈의 글로벌 마켓 오른쪽 🗺️ 히트맵 버튼으로 열 수 있습니다. 창 상단의 국장·미장 탭에서 국장을 선택하면 코스피·코스닥 주요 업종의 국내주식 히트맵을 볼 수 있어요."),
            ("히트맵 타일의 크기와 색은 무엇을 뜻하나요?", "타일 크기는 시가총액을 기반으로 완만하게 조정한 값(시총^0.55, 섹터 상한 36%)이고, 색은 등락률을 나타냅니다. 등락률 ±0.8%, ±2.5%를 기준으로 3단계 농도로 표시하며, 미국식·한국식 색상 기준을 선택할 수 있어요."),
            ("히트맵에는 어떤 종목이 나오나요?", "거래대금 상위 12개 섹터에서 최대 12종목씩, 모두 합쳐 최대 144종목이 나옵니다. 국장·미장 모두 네이버 금융의 주요 종목 데이터를 기준으로 구성해요."),
            ("주식 히트맵은 무료인가요? 데이터 출처는 어디인가요?", "네. 회원가입·로그인 없이 무료로 볼 수 있습니다. 국내외 주요 종목 시세는 네이버 금융의 공개 데이터를 기준으로 하며, 참고용 정보로 투자 권유가 아닙니다."),
        ],
        "caution": [
            "히트맵의 시세·등락률은 공개 데이터 기준으로 지연되거나 일시적으로 비어 있을 수 있으니 실제 매매 전 거래소·증권사 시세를 확인해 주세요.",
            "타일 면적은 시가총액을 완만하게 조정한 값(시총^0.55·섹터 상한 36%)으로 실제 시가총액 비율과 똑같지는 않습니다.",
            "마켓라이브의 모든 정보는 참고용이며 투자 권유가 아닙니다. 투자 판단과 결과의 책임은 본인에게 있어요.",
        ],
        "app_name": "마켓라이브 국내주식·미국주식 히트맵",
        "app_desc": "국장·미장 주요 주식을 12개 섹터, 최대 144종목의 사각형 타일로 보여 주는 무료 주식 히트맵. 타일 크기=시가총액 기반, 색=등락률, 국장·미장 전환과 한국식·미국식 색상 지원.",
        "category": "FinanceApplication",
        "feature_list": [
            "국내주식 히트맵 · 미국주식 히트맵 (국장/미장 전환)",
            "12섹터 × 최대 12종목 = 최대 144종목",
            "타일 크기 = 시가총액 기반, 색 = 등락률 3단계",
            "한국식(빨강↑·파랑↓) · 미국식(초록↑·빨강↓) 색상",
            "타일 탭 → 상세 차트 · 히트맵 캡처 공유 카드",
        ],
    },
}


# 깊이 있는 본문 — 각 페이지 "더 자세히 알아보기" 3개 블록 (Thin Content 방지)
GUIDE = {
    "lotto": [
        ("로또 번호 고르는 방법 — 자동·반자동·수동", "동행복권 용지에서는 한 장에 5개 게임을 고를 수 있고, 게임마다 <b>자동</b>(번호 전부 무작위), <b>반자동</b>(일부 번호 직접 선택), <b>수동</b>(6개 직접 선택)을 섞을 수 있어요. 마켓라이브의 로또 번호 뽑기에서 <b>고정수</b>를 지정하면 반자동처럼 원하는 번호를 고정한 채 나머지를 뽑을 수 있고, <b>제외수</b>로 후보를 좁히면 수동으로 고를 번호를 추릴 때 도움이 돼요. 실제 복권 구매는 동행복권 판매점 등 공식 판매처에서 해 주세요."),
        ("명당 배출점과 회차별 배출점을 읽는 법", "흔히 '명당'이라고 부르는 곳은 1등 당첨이 많이 나온 판매점을 뜻해요. 하지만 로또는 매 회차 완전히 무작위로 추첨되므로 특정 판매점이 다음 회차에 유리하지는 않아요. 마켓라이브에서는 회차별 <b>1등 배출점</b>의 구매 방식(자동·수동·반자동 배지)과 <b>2등 배출점</b> 목록을 동행복권 공식 자료 기준으로 보여 주니, 뉴스나 커뮤니티에서 본 배출점이 이번 회차에 실제로 있었는지 확인하는 용도로 써 보세요."),
        ("번호별 통계(HOT·COLD)를 보는 태도", "HOT 번호는 역대 출현 횟수가 많은 번호, COLD 번호는 최근 오랫동안 등장하지 않은 번호예요. 통계는 '요즘 어떤 번호가 자주 나왔는지' 흐름을 보는 자료일 뿐 다음 회차의 당첨 확률과는 아무 관계가 없어요. 고정수를 정할 때 재미로 참고하되, 여유 있는 범위에서 즐기는 것이 가장 좋아요."),
    ],
    "kimp": [
        ("김프가 생기는 이유", "한국 거래소는 원화 입출금·실명계좌·해외 송금 규제 등으로 글로벌 거래소와 시장이 완전히 연결돼 있지 않아요. 그래서 국내 수요가 커지면 업비트 가격이 해외보다 비싸지고(김프), 반대로 매도가 몰리면 해외보다 싸질 수 있어요(역프). 여기에 원/달러 환율 변동이 더해져 김프 숫자가 매일 달라지는 것이죠."),
        ("업비트·바이낸스 가격 차이를 비교할 때 주의점", "해외 거래소는 달러, 국내 거래소는 원화로 표시되고 원/달러 환율은 조회 시점에 따라 조금씩 달라요. 또 거래소마다 호가·체결 시각·수수료가 달라 같은 시각에도 가격이 다르게 보일 수 있어요. 이 페이지의 김프 계산기는 한 시점의 대표 가격을 넣어 계산하는 참고 도구이니, 실제 거래 전에는 각 거래소 화면의 주문 가능 가격과 수수료를 직접 확인해 주세요."),
        ("김프를 어떻게 활용하나요?", "높은 김프는 국내 시장이 과열됐다는 신호로 해석되기도 하고, 역프는 국내가 상대적으로 싸다는 뜻이에요. 다만 과거 사례를 보면 김프가 높다고 해서 곧바로 가격이 내려가거나 김프가 사라지는 것은 아니었어요. 청산맵·수급·시장 심리 같은 다른 지표와 함께 맥락으로 읽고, 단독 매매 근거로 쓰지 마세요."),
    ],
    "liquidation": [
        ("청산맵을 읽는 순서", "먼저 오른쪽 끝의 현재가 위치를 찾고, 그 위아래로 밝게 빛나는 띠를 살펴보세요. 보통 <b>숏(하락 베팅) 청산은 현재가 위쪽</b>, <b>롱(상승 베팅) 청산은 아래쪽</b>에 몰리는 경우가 많아요. 5분·15분·1시간은 단기 매매, 24시간·3일·7일은 스윙, 일봉부터 월봉까지는 중기 구간을 볼 때 쓰면 좋아요."),
        ("거래대금 모델과 실제 청산의 차이", "마켓라이브 청산 히트맵은 거래소 캔들 거래대금에 레버리지 가중치와 유지증거금 가정을 적용한 <b>추정 모델</b>이에요. 실제 청산 규모는 포지션 분포·개별 레버리지·거래소 정책에 따라 달라요. 그래서 실시간 실청산 피드를 함께 보며 '어느 가격대가 두껍게 쌓여 있는지'를 참고하는 정도로만 활용하는 게 안전해요."),
        ("청산맵·롱숏비율·미결제약정 함께 보기", "가격이 오르는데 미결제약정(OI)도 늘면 신규 롱 유입, 가격이 오르는데 OI가 줄면 숏커버링이에요. 반대로 가격이 내리면서 OI가 줄면 롱 청산으로 볼 수 있어요. 청산맵에서 아래쪽 띠가 두꺼울 때 가격이 그쪽으로 향하면 롱 청산이 연달아 나오며 하락이 커질 수 있어요."),
    ],
    "night-futures": [
        ("야간선물은 왜 보나요?", "한국 정규장이 끝난 뒤에도 미국 시장과 주요 경제 일정은 계속 움직여요. 코스피200 야간선물과 나스닥100·S&P500·다우 선물을 보면 다음 날 한국 시장이 어떤 분위기로 출발할지 가늠하는 힌트가 돼요. 다만 야간 흐름은 그날 밤 뉴스와 해외 변수에 따라 급하게 바뀔 수 있으니 참고 지표로만 봐 주세요."),
        ("KRX 야간거래 제도의 특징", "한국거래소는 2025년 6월부터 자체 야간거래를 운영하고 있어요. 거래시간은 <b>18:00~익일 06:00</b>이고, 거래일은 종료 시점(T+1일) 기준이며 휴장일은 야간거래 개시 시점 기준으로 정해요. 그래서 금요일 저녁에 시작하는 야간거래는 없고, 다음 날이 휴장이어도 오늘 정규장이 정상 개장했다면 오늘 저녁 야간거래는 열려요."),
        ("선물추종(CFD)과 실물 선물 구분", "마켓라이브 선물 목록에는 CME의 실물 나스닥100·S&P500·다우 선물과 인베스팅닷컴의 <b>선물추종(CFD)</b> 호가가 함께 있어요. 선물추종은 현물 지수 흐름을 따라 움직이는 차액결제 상품으로 만기·정산 구조가 실제 선물과 달라요. 행 옆 배지와 용어를 확인하고 같은 종류끼리 비교해 주세요."),
    ],
    "paper-trade": [
        ("처음 연습하는 분을 위한 순서", "국장 주식부터 현물 1×(레버리지 없음)로 시작해 시장가·지정가 주문과 체결 과정에 익숙해지고, 그다음 코인 선물을 낮은 레버리지(1×~3×)로 조금씩 연습해 보세요. 레버리지를 올리면 예상 청산가가 현재가에 가까워져 작은 변동에도 강제 청산될 수 있어요."),
        ("지정가 주문과 미체결 관리", "지정가 매수는 현재가가 내가 정한 가격 이하일 때, 지정가 매도·숏은 지정가 이상일 때 자동 체결돼요. 체결 전까지는 주문가능 금액이 묶여 미체결 목록에 남고, 취소하면 다시 풀려요. 차트 위 십자가를 드래그하면 그 가격이 지정가 입력칸에 자동으로 들어가 편해요."),
        ("연습과 실제 투자의 차이", "모의투자는 실제 돈이 들지 않고 수수료·세금·슬리피지도 반영하지 않아요. 실제 투자에서는 이런 비용과 호가 공백, 심리적 흔들림이 결과를 바꿔요. 성적표의 승률·손익 통계는 연습 기록으로만 보고, 실제 투자 전에는 충분히 공부하고 감당할 수 있는 금액만 사용해 주세요."),
    ],
    "heatmap": [
        ("히트맵에서 시장 분위기 읽기", "화면에서 큰 타일이 빨갛다면 시가총액 상위 대형주가 강하다는 뜻이고, 여러 섹터 타일이 한 색으로 칠해지면 업종 전체에 자금이 쏠리거나 빠지고 있다는 신호예요. 반대로 빨강과 파랑이 섞여 있으면 종목 장세(순환매)일 수 있어요. 타일 크기와 색만 훑어도 오늘 시장의 주도 섹터와 소외 섹터가 한눈에 들어와요."),
        ("국내주식 히트맵과 코스피·코스닥", "국내주식 히트맵은 거래대금 상위 12개 업종에서 각각 최대 12종목을 골라요. 코스피 대형주와 코스닥 성장주가 섞여 나오므로, 섹터를 가로질러 같은 색이 번지는지 보면 오늘의 주도 업종을 빠르게 찾을 수 있어요. 홈의 섹터·테마 강도 카드와 함께 보면 업종 78개와 테마 264개의 흐름까지 이어서 볼 수 있어요. 강한 업종의 대표 타일을 눌러 상세 차트에서 거래량·수급과 함께 확인해 보세요."),
        ("미국주식 히트맵과 시간대", "미국주식 히트맵은 한국 시간 밤~새벽에 움직이는 미국 시장을 반영해요. 한국 장중에는 직전 미국장 마감 결과가 보이므로, 국내주식 히트맵과 미국주식 히트맵을 번갈아 보며 밤사이 어떤 섹터가 강했는지 확인해 보세요. 궁금한 타일을 누르면 상세 차트로 이어져요. 미국주식 히트맵은 미국식(초록↑·빨강↓) 색상이 익숙하니, 상단 색상 토글로 한국식·미국식 기준을 바꿔 보며 익혀 보세요."),
    ],
}

REL_META = {
    "lotto": ("🍀", "로또 번호 생성기", "무료 로또 번호 추천, 당첨 번호·명당 배출점·번호별 통계까지."),
    "kimp": ("💰", "김치프리미엄 · 김프 계산기", "업비트·해외 시세·환율로 실시간 김프 확인과 직접 계산."),
    "liquidation": ("💥", "코인 청산맵", "비트코인·이더리움 청산 히트맵, 실청산·롱숏비율·OI."),
    "night-futures": ("🌙", "코스피200 야간선물", "야간선물 18:00~06:00, 나스닥·S&P500·다우 선물 실시간."),
    "paper-trade": ("🎮", "무료 주식·코인 모의투자", "1억 가상머니, 로그인 없이 주식·코인 선물 연습."),
    "heatmap": ("🗺️", "국내·미국주식 히트맵", "코스피·코스닥과 미국 섹터를 타일 한눈에."),
}


# ──────────────────────────────────────────────────────────────
# HTML 조립
# ──────────────────────────────────────────────────────────────
def esc(s):
    return html.escape(str(s), quote=True)


def jsonld_for(slug, p):
    url = f"{SITE}/{slug}/"
    graph = [
        {
            "@type": "WebPage",
            "@id": url + "#webpage",
            "url": url,
            "name": p["title"],
            "description": p["desc"],
            "inLanguage": "ko-KR",
            "isPartOf": {"@id": SITE + "/#website"},
            "about": {"@id": url + "#webapp"},
            "breadcrumb": {"@id": url + "#breadcrumb"},
            "primaryImageOfPage": {"@type": "ImageObject", "url": OG_IMG},
        },
        {
            "@type": "WebApplication",
            "@id": url + "#webapp",
            "url": url,
            "name": p["app_name"],
            "description": p["app_desc"],
            "applicationCategory": p["category"],
            "operatingSystem": "Web",
            "browserRequirements": "JavaScript",
            "inLanguage": "ko-KR",
            "isAccessibleForFree": True,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
            "image": OG_IMG,
            "featureList": p["feature_list"],
            "publisher": {"@id": SITE + "/#organization"},
            "isPartOf": {"@id": SITE + "/#website"},
        },
        {
            "@type": "FAQPage",
            "@id": url + "#faq",
            "inLanguage": "ko-KR",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in p["faqs"]
            ],
        },
        {
            "@type": "BreadcrumbList",
            "@id": url + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "마켓라이브", "item": SITE + "/"},
                {"@type": "ListItem", "position": 2, "name": p["crumb"], "item": url},
            ],
        },
    ]
    s = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return s.replace("</", "<\\/")


def related_html(slug):
    out = []
    for s in SLUGS:
        if s == slug:
            continue
        em, name, desc = REL_META[s]
        out.append(f'<a href="/{s}/"><span class="re">{em}</span><b>{esc(name)}</b><span>{esc(desc)}</span><em>열어 보기 →</em></a>')
    return "\n".join(out)


def build_page(slug, p):
    url = f"{SITE}/{slug}/"
    css = BASE_CSS + MOCK_CSS[slug]
    faq_html = "\n".join(
        f'<details><summary>{esc(q)}</summary><div class="ans">{html.escape(a)}</div></details>'
        for q, a in p["faqs"]
    )
    feat_html = "\n".join(
        f'<article class="card"><span class="em" aria-hidden="true">{em}</span><h3>{esc(t)}</h3><p>{d}</p></article>'
        for em, t, d in p["features"]
    )
    step_html = "\n".join(
        f'<div class="step"><span class="n" aria-hidden="true">{i + 1}</span><div><b>{esc(t)}</b><p>{d}</p></div></div>'
        for i, (t, d) in enumerate(p["steps"])
    )
    terms_html = "\n".join(
        f'<div><dt>{esc(t)}</dt><dd>{d}</dd></div>' for t, d in p["terms"]
    )
    caution_html = "\n".join(f"<li>{esc(c)}</li>" for c in p["caution"])
    guide_html = "\n".join(
        f'<article class="card"><h3>{esc(t)}</h3><p>{d}</p></article>' for t, d in GUIDE[slug]
    )
    chips_html = "".join(f"<li>{esc(c)}</li>" for c in p["chips"])
    extra = p.get("extra", "")
    extra_after = p.get("extra_after")
    extra_features = extra if extra_after == "features" else ""
    extra_steps = extra if extra_after == "steps" else ""

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<meta name="theme-color" content="#0b111e" />
<meta name="color-scheme" content="dark" />
<title>{esc(p["title"])}</title>
<meta name="description" content="{esc(p["desc"])}" />
<meta name="robots" content="index,follow,max-image-preview:large" />
<link rel="canonical" href="{url}" />
<link rel="alternate" hreflang="ko" href="{url}" />
<link rel="alternate" hreflang="x-default" href="{url}" />
<link rel="icon" href="/favicon.ico?v=4.12.48" sizes="any" />
<link rel="icon" type="image/png" sizes="48x48" href="/icons/icon-48.png?v=4.12.48" />
<link rel="apple-touch-icon" sizes="180x180" href="/icons/apple-touch-icon.png?v=4.12.48" />
<meta property="og:type" content="website" />
<meta property="og:locale" content="ko_KR" />
<meta property="og:site_name" content="마켓라이브" />
<meta property="og:url" content="{url}" />
<meta property="og:title" content="{esc(p["og_title"])}" />
<meta property="og:description" content="{esc(p["og_desc"])}" />
<meta property="og:image" content="{OG_IMG}" />
<meta property="og:image:type" content="image/png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="마켓라이브 — 실시간 코스피·야간선물·나스닥 선물·코인 시세" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:site" content="@marketlive_kr" />
<meta name="twitter:creator" content="@marketlive_kr" />
<meta name="twitter:title" content="{esc(p["og_title"])}" />
<meta name="twitter:description" content="{esc(p["og_desc"])}" />
<meta name="twitter:image" content="{OG_IMG}" />
<script type="application/ld+json">
{jsonld_for(slug, p)}
</script>
<style>{css}</style>
</head>
<body>
<a class="skip" href="#main">본문 바로가기</a>
<header class="hd">
  <div class="wrap">
    <a class="brand" href="/"><img src="/icons/icon-192.png?v=4.12.48" width="32" height="32" alt="마켓라이브 로고" /><span>마켓<i>라이브</i></span></a>
    <span class="tag">무료 도구</span>
    <nav aria-label="도구 메뉴">
      <a class="lnk" href="#tools">다른 도구</a>
      <a class="go" href="{p["cta_href"]}">열기 →</a>
    </nav>
  </div>
</header>

<main id="main">
  <div class="wrap">
    <section class="hero">
      <div>
        <nav class="crumb" aria-label="현재 위치"><a href="/">마켓라이브</a><span aria-hidden="true">›</span><span>{esc(p["crumb"])}</span></nav>
        <div class="eyebrow">{esc(p["eyebrow"])}</div>
        <h1>{p["h1"]}</h1>
        <p class="lead">{p["lead"]}</p>
        <a class="cta" href="{p["cta_href"]}">{CTA_TEXT}</a>
        <p class="ctanote">{esc(p["cta_note"])}</p>
        <ul class="chips" aria-label="주요 특징">{chips_html}</ul>
      </div>
      <div>{p["mock"]()}</div>
    </section>

    <section class="blk" id="features">
      <span class="kick">무엇을 할 수 있나요</span>
      <h2>주요 기능</h2>
      <p class="sub">{esc(p["crumb"])} 기능을 표로 정리했어요. 아래 기능은 모두 마켓라이브에서 무료·로그인 없이 쓸 수 있어요.</p>
      <div class="grid g3">
{feat_html}
      </div>
{extra_features}
    </section>

    <section class="blk" id="how">
      <span class="kick">이렇게 사용해요</span>
      <h2>사용 방법</h2>
      <div class="steps">
{step_html}
      </div>
{extra_steps}
    </section>

    <section class="blk" id="terms">
      <span class="kick">용어 설명</span>
      <h2>알아두면 좋은 용어</h2>
      <dl class="terms">
{terms_html}
      </dl>
    </section>

    <section class="blk" id="guide">
      <span class="kick">더 자세히 알아보기</span>
      <h2>알아두면 도움이 되는 이야기</h2>
      <div class="grid g3">
{guide_html}
      </div>
    </section>

    <section class="blk" id="faq">
      <span class="kick">자주 묻는 질문</span>
      <h2>FAQ</h2>
      <div class="faq">
{faq_html}
      </div>
      <div class="caution" id="caution">
        <b>⚠️ 꼭 확인해 주세요</b>
        <ul>
{caution_html}
        </ul>
      </div>
    </section>

    <section class="band" aria-label="마켓라이브 열기">
      <h2>지금 마켓라이브에서 무료로 열어 보세요</h2>
      <p>{esc(p["cta_note"])} 회원가입·로그인·앱 설치 없이 바로 쓸 수 있어요.</p>
      <a class="cta" href="{p["cta_href"]}">{CTA_TEXT}</a>
    </section>

    <section class="blk" id="tools">
      <span class="kick">다른 무료 도구</span>
      <h2>함께 보면 좋은 도구</h2>
      <div class="rel">
{related_html(slug)}
      </div>
    </section>
  </div>
</main>

<footer class="ft">
  <div class="wrap">
    <nav aria-label="사이트 안내">
      <a href="/">마켓라이브 홈</a>
      <a href="/about.html">서비스 소개</a>
      <a href="/privacy.html">개인정보처리방침</a>
      <a href="mailto:marketlive.kr@gmail.com">문의</a>
    </nav>
    <small>© 2026 마켓라이브 · https://marketlive.kr/ · 문의 marketlive.kr@gmail.com<br />
    마켓라이브의 모든 시세·통계·수치는 참고용 정보이며 투자 권유가 아닙니다. 투자 판단과 결과의 책임은 본인에게 있습니다.<br />
    페이지 버전 v{VER}</small>
  </div>
</footer>
</body>
</html>
"""


def main():
    for slug in SLUGS:
        d = ROOT / slug
        d.mkdir(exist_ok=True)
        out = d / "index.html"
        out.write_text(build_page(slug, PAGES[slug]), encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)}  ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
