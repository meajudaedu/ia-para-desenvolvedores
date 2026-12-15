"""Rodar código que veio de um modelo num contêiner isolado.

uv run python -m cap23.isolado

Sem rede, disco só de leitura, usuário sem privilégio, limites de
memória, processos e tempo. O código gerado não vê segredos do
ambiente porque nenhum é passado para o contêiner.
"""
import subprocess

IMAGEM = "python:3.14-slim"
OPCOES = ["--rm", "--network", "none", "--read-only",
          "--tmpfs", "/tmp:size=16m", "--memory", "256m",
          "--cpus", "1", "--pids-limit", "64",
          "--cap-drop", "ALL",
          "--security-opt", "no-new-privileges",
          "--user", "65534:65534"]


def rodar(codigo: str, tempo: int = 20) -> tuple[int, str]:
    cmd = ["docker", "run", *OPCOES, IMAGEM,
           "python", "-I", "-c", codigo]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=tempo)
    except subprocess.TimeoutExpired:
        return -1, "tempo esgotado"
    return r.returncode, (r.stdout + r.stderr).strip()


TENTATIVAS = {
    "rede": "import urllib.request as u; "
            "u.urlopen('http://example.com', timeout=3)",
    "escrever": "open('/app.py', 'w').write('x')",
    "segredo": "import os; print(os.environ.get("
               "'AURORA_CHAVE', 'sem chave no ambiente'))",
    "tmp": "open('/tmp/a.txt', 'w').write('ok'); print('ok')",
}


def main() -> None:
    for nome, codigo in TENTATIVAS.items():
        status, saida = rodar(codigo)
        ultima = saida.splitlines()[-1] if saida else ""
        print(f"{nome:9} saída {status:2}  {ultima[:46]}")


if __name__ == "__main__":
    main()
