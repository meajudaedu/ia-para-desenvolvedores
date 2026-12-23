# Capítulo 1 — O novo cenário do desenvolvimento de software

**Laboratório 1:** entender, documentar, testar e refatorar o módulo de comissões da Aurora (PHP)
com um assistente de IA. No livro: páginas 14 a 25.

**Pré-requisitos:** PHP 8.3 ou superior. O Composer é opcional.

```bash
cd capitulos/cap01-cenario

# com Composer
composer install
vendor/bin/phpunit

# sem Composer
php ferramentas/mini-phpunit.php tests/ComissaoCaracterizacaoTest.php
```

**Resultado esperado:** 24 testes passam. São 12 casos, e cada um roda no código antigo e no refatorado.

- `legado/comissoes.php`: o código de 2017, como está.
- `src/Comissao.php`: a versão refatorada (solução do laboratório).
- `tests/`: os testes de caracterização.
- `ferramentas/mini-phpunit.php`: executor mínimo, para quem está sem Composer.
- `solucoes/`: respostas dos exercícios (página 651 do livro).
