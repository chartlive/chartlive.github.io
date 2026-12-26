#!/usr/bin/env bash
# build_pages.sh — Whitelist-only public artifact builder for Cloudflare Pages
# Excludes .git (1.3G), screenshots (855M), tests (9.2M), worker/ (812K),
# tools/, deploy/, README.md, v412*-report.json, etc.
# Zero internal source or PII leakage into the public web root.
set -euo pipefail

SRC="${1:-.}"
OUT="${2:-_dist}"

rm -rf "$OUT"
mkdir -p "$OUT"

# 1. Public root files (explicit whitelist)
ROOT_FILES=(
  index.html
  404.html
  about.html
  privacy.html
  ads.txt
  robots.txt
  sitemap.xml
  favicon.ico
  og-banner.png
  manifest.json
  manifest.webmanifest
  sw.js
  styles.css
  app.js
  i18n.js
  i18n-data.js
  v480_widgets.css
  v480_widgets.js
  v483_report.css
  v483_report.js
  v486_news_rank.css
  v486_news_rank.js
  luna_routine.js
  ml_company_info.js
  ml_fortune.js
  ml_lotto_game.js
  ml_nickname.js
  ml_paper_trade.js
  ml_portfolio.js
  ml_quote_game.js
  ml_rt_client.js
  ml_chart_ind.js
  ml_chart_extras.js
  ml_sync_share.js
  ml_omni_search.js
  ml_market_funds.js
  ml_market_funds.css
  ml_kr_flow_credit.js
  ml_stock_brief.js
  ml_stress_game.js
  ml_why_moved.js
  ml_xmas.js
  cbdf27cb493d4bba9fa615091a4a63c5.txt
  google4c106aeff053445f.html
  _headers
  _redirects
)

for f in "${ROOT_FILES[@]}"; do
  if [ -f "$SRC/$f" ]; then
    cp "$SRC/$f" "$OUT/$f"
  else
    echo "[WARN] missing optional root file: $f" >&2
  fi
done

# 2. Public subdirectories (explicit whitelist)
# NOTE: assets/backup_normal is excluded automatically below
PUB_DIRS=(
  assets
  data
  data-sources
  en
  ja
  zh
  fortune
  guide
  heatmap
  icons
  kimp
  liquidation
  lotto
  night-futures
  paper-trade
  report
)

for d in "${PUB_DIRS[@]}"; do
  if [ -d "$SRC/$d" ]; then
    cp -r "$SRC/$d" "$OUT/$d"
  fi
done

# Drop backup folder inside assets
rm -rf "$OUT/assets/backup_normal"

# 3. Safety assertions — fail build if any private/internal path leaked
FORBIDDEN=(
  worker
  tests
  screenshots
  tools
  deploy
  docs
  shortlink-pages
  README.md
  deploy.sh
  .git
  .gitignore
  .vercelignore
)
for bad in "${FORBIDDEN[@]}"; do
  if [ -e "$OUT/$bad" ]; then
    echo "[FAIL] Forbidden path leaked into _dist: $bad" >&2
    exit 1
  fi
done

if find "$OUT" -maxdepth 1 -name 'v412*-report.json' | grep -q .; then
  echo "[FAIL] Diagnostic JSON report leaked into _dist" >&2
  exit 1
fi

# v4.12.90 · 내부 스크립트·문서(.py · _worker.js · .sql · .md) 유출 0건 — shortlink-pages/ 는 별도 Pages 프로젝트(s.marketlive.kr) 소스라 제외
if find "$OUT" \( -name '*.py' -o -name '_worker.js' -o -name '*.sql' -o -name '*.md' \) | grep -q .; then
  echo "[FAIL] Internal script/doc leaked into _dist:" >&2
  find "$OUT" \( -name '*.py' -o -name '_worker.js' -o -name '*.sql' -o -name '*.md' \) >&2
  exit 1
fi

echo "[OK] Public Pages bundle built at $OUT:"
du -sh "$OUT"
find "$OUT" -maxdepth 1 | sort
