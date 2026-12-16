#!/usr/bin/env python3
"""quickjs로 app.js를 스텁 환경에서 실행해 순수 로직(병합·지표·게이지·일정)을 검증."""
import quickjs, json

src = open('/workspace/projects/market-live/app.js', encoding='utf-8').read()

prelude = r"""
var __store = {};
var localStorage = {
  getItem: function(k){ return Object.prototype.hasOwnProperty.call(__store,k) ? __store[k] : null; },
  setItem: function(k,v){ __store[k] = String(v); },
  removeItem: function(k){ delete __store[k]; }
};
var document = {
  documentElement: { dataset:{ theme:'dark', colors:'kr' }, style:{ setProperty:function(){} } },
  addEventListener: function(){}, querySelector: function(){ return null; }, querySelectorAll: function(){ return []; },
  createElement: function(){ return { style:{}, setAttribute:function(){}, appendChild:function(){}, }; },
  body: { appendChild:function(){}, removeChild:function(){}, style:{} },
  visibilityState: 'visible'
};
var window = {
  __errs: [], __netFails: [], addEventListener: function(){},
  devicePixelRatio: 2, isSecureContext: false,
  getComputedStyle: function(){ return { getPropertyValue: function(){ return '#888888'; } }; },
  location: { search: '' }, setTimeout: function(){}, clearTimeout: function(){}
};
var navigator = { onLine: true, userAgent: 'test' };
var Intl = {
  DateTimeFormat: function(locale, opts){
    opts = opts || {};
    var tz = opts.timeZone || 'UTC';
    var off = tz === 'Asia/Seoul' ? 9 * 3600e3 : tz === 'UTC' ? 0 : -5 * 3600e3;
    var WD = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
    var p2 = function(n){ return (n < 10 ? '0' : '') + n; };
    var partsOf = function(d){
      var x = new Date(d.getTime() + off);
      var out = [
        { type:'year', value:String(x.getUTCFullYear()) },
        { type:'month', value:p2(x.getUTCMonth()+1) },
        { type:'day', value:p2(x.getUTCDate()) },
        { type:'hour', value:p2(x.getUTCHours()) },
        { type:'minute', value:p2(x.getUTCMinutes()) },
        { type:'second', value:p2(x.getUTCSeconds()) },
        { type:'weekday', value:WD[x.getUTCDay()] }
      ];
      return out;
    };
    this.formatToParts = function(d){ return partsOf(d); };
    this.format = function(d){
      var o = {}; partsOf(d).forEach(function(p){ o[p.type] = p.value; });
      return o.hour + ':' + o.minute + ':' + o.second;
    };
  }
};
var location = window.location;
var fetch = function(){ return Promise.reject(new Error('no net')); };
var requestAnimationFrame = function(){ return 1; };
var WebSocket = undefined;
var ResizeObserver = undefined;
"""

checks = r"""
// 1) 카탈로그·CNBC 심볼
var fut = ITEMS.filter(function(i){ return i.cat === 'fut'; });
var grp = {};
fut.forEach(function(i){ var g = i.grp || '-'; grp[g] = (grp[g]||0)+1; });
print('futures=' + fut.length + ' groups=' + JSON.stringify(grp));
var noGrp = fut.filter(function(i){ return !i.grp; }).length;
print('futures_without_group=' + noGrp);
print('cnbc_symbols=' + CNBC_SYMBOLS.length);
var dup = {}; var dupIds = [];
ITEMS.forEach(function(i){ if (dup[i.id]) dupIds.push(i.id); dup[i.id]=1; });
print('dup_ids=' + JSON.stringify(dupIds));

// 2) 봉 병합 (1분 3개 → 3분)
var base = [
  { t: 0, o: 10, h: 12, l: 9,  c: 11, v: 1 },
  { t: 60000, o: 11, h: 13, l: 10, c: 12, v: 2 },
  { t: 120000, o: 12, h: 12, l: 8, c: 9, v: 3 },
  { t: 180000, o: 9, h: 10, l: 7, c: 8, v: 4 }
];
var it = { id:'x', src:'cnbc', mk:'FUT' };
var m3 = aggTo(base, 180000, it, 'tz');
print('agg3=' + JSON.stringify(m3));

// 3) 월·년 병합
var days = [
  { t: msKst(2026,1,5), o:1,h:2,l:0.5,c:1.5,v:10 },
  { t: msKst(2026,3,9), o:2,h:3,l:1.5,c:2.5,v:20 },
  { t: msKst(2027,2,9), o:3,h:4,l:2.5,c:3.5,v:30 }
];
print('aggMonth=' + JSON.stringify(aggTo(days, 'MO', it, 'kst')));
print('aggYear=' + JSON.stringify(aggTo(days, 'Y', it, 'kst')));

// 4) 이평·볼린저
var closes = [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22];
var s5 = smaOf(closes, 5);
print('sma5_last=' + s5[21] + ' sma5_3=' + s5[3] + ' sma5_4=' + s5[4]);
var bb = bollOf(closes, 20, 2);
print('bb_last=' + JSON.stringify([Number(bb.up[21].toFixed(4)), Number(bb.mid[21].toFixed(4)), Number(bb.lo[21].toFixed(4))]));

// 5) 게이지·D-day·일정
print('gauge_len=' + gaugeHtml(6,'극단적 공포','#00f').length);
print('dday_today=' + dday(Date.now()));
print('econ=' + ECON.length + ' first=' + new Date(ECON[0].t).toISOString() + ' ' + ECON[0].name);

// 6) 가격 표기 (선물 단위)
var cocoa = itemById('cocoa'), corn = itemById('corn');
print('price_cocoa=' + pricePlain(cocoa, 5174) + ' | price_corn=' + pricePlain(corn, 442.75) + ' | price_jpyfx=' + pricePlain(itemById('jpyfx'), 0.006218));

// 7) 기본 뷰·주기
print('tf_keys=' + TF_KEYS.join(',') + ' big=' + TF_BIG.join(','));
print('defaultView_D=' + JSON.stringify(defaultView(250,'D')) + ' defaultView_MO=' + JSON.stringify(defaultView(112,'MO')));
print('fmtXTime_min=' + fmtXTime(msKst(2026,12,16,9,5),'1m') + ' month=' + fmtXTime(msKst(2026,12,1),'MO') + ' year=' + fmtXTime(msKst(2026,1,1),'Y'));
"""

ctx = quickjs.Context()
ctx.add_callable('print', lambda *a: print(*a))
ctx.eval(prelude)
try:
    ctx.eval(src)
    print('APP LOADED OK')
except Exception as e:
    print('LOAD ERROR:', e)
    raise SystemExit(1)
try:
    ctx.eval(checks)
except Exception as e:
    print('CHECK ERROR:', e)
