#!/usr/bin/env bash
# Cria um projeto Laravel 13 e copia os arquivos do laboratório.
#   bash instalar.sh ../api-laravel
set -euo pipefail
destino=${1:?informe a pasta do projeto}
aqui=$(cd "$(dirname "$0")" && pwd)
composer create-project laravel/laravel "$destino" "^13.0"
cd "$destino"
composer require laravel/ai
php artisan vendor:publish --provider="Laravel\Ai\AiServiceProvider"
(cd "$aqui" && find app config database routes tests -type f \
    ! -name console-acrescimo.php) | while read -r f; do
  mkdir -p "$(dirname "$f")"; cp "$aqui/$f" "$f"
done
cat "$aqui/routes/console-acrescimo.php" >> routes/console.php
sed -i "s#web: __DIR__.'/../routes/web.php',#&\n        api: __DIR__.'/../routes/api.php',#" bootstrap/app.php
php artisan migrate
php artisan test --filter=ApiDeIaTest
