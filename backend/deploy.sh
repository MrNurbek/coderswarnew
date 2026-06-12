#!/bin/bash
# ═══════════════════════════════════════════════════════════════
#  Coders War — Backend Deploy Script
#  Ishlatish:
#    bash deploy.sh              → yangilash (git pull + rebuild)
#    bash deploy.sh --first-run  → birinchi marta (build + seed + superuser)
# ═══════════════════════════════════════════════════════════════
set -euo pipefail

FIRST_RUN=false
[[ "${1:-}" == "--first-run" ]] && FIRST_RUN=true

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║      Coders War — Deploy Script          ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── Tekshiruvlar ─────────────────────────────────────────────────
if [ ! -f ".env.production" ]; then
    echo "❌ .env.production fayli topilmadi!"
    echo "   cp .env.production.example .env.production"
    echo "   va kerakli qiymatlarni to'ldiring."
    exit 1
fi

command -v docker >/dev/null 2>&1 || { echo "❌ Docker o'rnatilmagan!"; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "❌ Docker Compose v2 o'rnatilmagan!"; exit 1; }

# ── Frontend papkasini tayyorlash ────────────────────────────────
FRONTEND_DIR="/srv/coderswar/frontend"
if [ ! -d "$FRONTEND_DIR" ]; then
    echo "📁 Frontend papkasi yaratilmoqda: $FRONTEND_DIR"
    mkdir -p "$FRONTEND_DIR"
fi

# ── Birinchi ishga tushirish ──────────────────────────────────────
if [ "$FIRST_RUN" = true ]; then
    echo "🔧 Birinchi sozlash boshlandi..."

    echo "📦 Docker imagellar build qilinmoqda..."
    docker compose --env-file .env.production build --no-cache

    echo "🚀 Konteynerlar ishga tushirilmoqda..."
    docker compose --env-file .env.production up -d

    echo "⏳ Web server tayyor bo'lishini kutmoqda (30 sek)..."
    sleep 30

    echo "🌱 Boshlang'ich ma'lumotlar yuklanmoqda..."
    docker compose exec web python manage.py seed_coderswar
    docker compose exec web python manage.py seed_semester1_content

    echo ""
    echo "👤 Superuser yarating:"
    docker compose exec web python manage.py createsuperuser

    echo ""
    echo "✅ Birinchi sozlash tugadi!"
    echo ""
    echo "⚠️  Frontend fayllarini yuklash uchun:"
    echo "   LOCAL mashinangizda:  bash sync-frontend.sh USER@SERVER_IP"

# ── Yangilash (normal deploy) ─────────────────────────────────────
else
    echo "⬇️  So'nggi o'zgarishlar yuklanmoqda..."
    BRANCH="${DEPLOY_BRANCH:-$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo main)}"
    git pull --ff-only origin "$BRANCH"

    echo "🏗️  Yangi image'lar build qilinmoqda..."
    docker compose --env-file .env.production build web worker beat

    echo "🔄 Web, worker, beat va nginx konteynerlari qayta ishga tushirilmoqda..."
    docker compose --env-file .env.production up -d web worker beat nginx

    echo "⏳ Tayyor bo'lishini kutmoqda..."
    sleep 8

    echo "✅ Backend yangilandi!"
    echo ""
    echo "⚠️  Agar frontend fayllar ham o'zgargan bo'lsa:"
    echo "   LOCAL mashinangizda: bash sync-frontend.sh USER@SERVER_IP"
fi

echo ""
echo "📊 Konteynerlar holati:"
docker compose ps

echo ""
echo "📋 Web server (oxirgi 15 qator):"
docker compose logs --tail=15 web
