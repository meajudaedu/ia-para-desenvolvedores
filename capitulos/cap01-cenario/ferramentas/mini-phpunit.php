<?php
// Executor mínimo, compatível com o subconjunto do PHPUnit usado neste laboratório
// (TestCase, assertSame e o atributo DataProvider). Serve para rodar os testes onde o
// Composer não está disponível. No seu projeto, use o PHPUnit de verdade.

namespace PHPUnit\Framework\Attributes {
    #[\Attribute(\Attribute::TARGET_METHOD | \Attribute::IS_REPEATABLE)]
    final class DataProvider { public function __construct(public string $methodName) {} }
}

namespace PHPUnit\Framework {
    final class AssertionFailedError extends \Exception {}
    abstract class TestCase
    {
        public function assertSame(mixed $esperado, mixed $obtido): void
        {
            if ($esperado !== $obtido) {
                throw new AssertionFailedError(var_export($esperado, true) . ' !== ' . var_export($obtido, true));
            }
        }
    }
}

namespace {
    $arquivo = $argv[1] ?? exit("uso: php mini-phpunit.php ArquivoTest.php\n");
    $antes = get_declared_classes();
    require $arquivo;
    $ok = 0; $falhas = [];
    foreach (array_diff(get_declared_classes(), $antes) as $classe) {
        $ref = new ReflectionClass($classe);
        if (!$ref->isSubclassOf(PHPUnit\Framework\TestCase::class) || $ref->isAbstract()) continue;
        foreach ($ref->getMethods() as $m) {
            if (!str_starts_with($m->getName(), 'test')) continue;
            $attrs = $m->getAttributes(PHPUnit\Framework\Attributes\DataProvider::class);
            $dados = $attrs ? $classe::{$attrs[0]->newInstance()->methodName}() : ['' => []];
            foreach ($dados as $nome => $args) {
                try { $m->invokeArgs(new $classe(), $args); $ok++; }
                catch (Throwable $e) { $falhas[] = "{$m->getName()} [{$nome}]: {$e->getMessage()}"; }
            }
        }
    }
    foreach ($falhas as $f) echo "FALHOU $f\n";
    printf("%d testes, %d passaram, %d falharam\n", $ok + count($falhas), $ok, count($falhas));
    exit($falhas ? 1 : 0);
}
