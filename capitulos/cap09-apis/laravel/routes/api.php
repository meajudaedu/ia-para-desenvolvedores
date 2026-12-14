<?php

use App\Http\Controllers\RespostaController;
use App\Http\Middleware\ChaveDaAplicacao;
use Illuminate\Support\Facades\Route;

Route::middleware(ChaveDaAplicacao::class)->group(function () {
    Route::post('/v1/respostas',
        [RespostaController::class, 'responder']);
    Route::post('/v1/respostas/fluxo',
        [RespostaController::class, 'transmitir']);
});
