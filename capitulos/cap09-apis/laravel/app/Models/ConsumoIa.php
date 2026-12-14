<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class ConsumoIa extends Model
{
    protected $table = 'consumo_ia';

    protected $fillable = ['empresa', 'usuario', 'tokens_entrada',
        'tokens_saida', 'custo_usd'];
}
