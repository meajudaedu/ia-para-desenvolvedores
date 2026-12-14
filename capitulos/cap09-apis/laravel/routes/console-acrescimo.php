})->purpose('Display an inspiring quote');

Artisan::command('aurora:chave {empresa} {usuario}',
    function (string $empresa, string $usuario) {
        $chave = 'aur_'.Illuminate\Support\Str::random(43);
        App\Models\ChaveAplicacao::create([
            'hash' => hash('sha256', $chave),
            'empresa' => $empresa,
            'usuario' => $usuario,
        ]);
        $this->line($chave);   // mostrada uma vez
    })->purpose('Cria uma chave de aplicação da Aurora');
