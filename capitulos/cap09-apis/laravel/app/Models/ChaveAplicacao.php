<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class ChaveAplicacao extends Model
{
    protected $table = 'chaves_aplicacao';

    protected $fillable = ['hash', 'empresa', 'usuario'];
}
