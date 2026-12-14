<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('chaves_aplicacao', function (Blueprint $t) {
            $t->id();
            $t->string('hash', 64)->unique();
            $t->string('empresa');
            $t->string('usuario');
            $t->timestamps();
        });
        Schema::create('consumo_ia', function (Blueprint $t) {
            $t->id();
            $t->string('empresa')->index();
            $t->string('usuario');
            $t->unsignedInteger('tokens_entrada');
            $t->unsignedInteger('tokens_saida');
            $t->decimal('custo_usd', 12, 6);
            $t->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('consumo_ia');
        Schema::dropIfExists('chaves_aplicacao');
    }
};
