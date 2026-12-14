<?php

namespace App\Ai\Agents;

use Laravel\Ai\Attributes\MaxTokens;
use Laravel\Ai\Attributes\Timeout;
use Laravel\Ai\Contracts\Agent;
use Laravel\Ai\Promptable;

#[Timeout(30)]
#[MaxTokens(800)]
class AssistenteComercial implements Agent
{
    use Promptable;

    public function instructions(): string
    {
        return 'Você é o assistente comercial da Distribuidora '
            .'Aurora. Responda em português, em até cinco '
            .'frases, e diga quando não souber.';
    }
}
