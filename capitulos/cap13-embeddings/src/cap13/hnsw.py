"""Experimento: quanto o HNSW erra e quanto ele acelera.

Cria uma tabela com vetores sintéticos, mede a busca exata e a
busca pelo índice HNSW com vários valores de ef_search.

uv run python -m cap13.hnsw [--linhas 50000] [--aleatorio]
"""
import argparse
import os
import time

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

DIM = 384


def gerar(gerador, n: int, estruturado: bool) -> np.ndarray:
    """Aleatório puro ou com poucas direções de variação.

    Embeddings reais variam em poucas direções principais; o
    modo estruturado imita isso com 24 fatores e algum ruído.
    """
    if estruturado:
        base = np.random.default_rng(7).normal(size=(24, DIM))
        v = (gerador.normal(size=(n, 24)) @ base
             + 0.3 * gerador.normal(size=(n, DIM)))
    else:
        v = gerador.normal(size=(n, DIM))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--linhas", type=int, default=50_000)
    args.add_argument("--consultas", type=int, default=100)
    args.add_argument("--aleatorio", action="store_true")
    opcoes = args.parse_args()
    gerador = np.random.default_rng(13)
    con = psycopg.connect(os.environ["DATABASE_URL"],
                          autocommit=True)
    register_vector(con)
    con.execute("DROP TABLE IF EXISTS cap13_sintetico")
    con.execute("CREATE TABLE cap13_sintetico "
                "(id int PRIMARY KEY, v vector(384))")
    estruturado = not opcoes.aleatorio
    vetores = gerar(gerador, opcoes.linhas, estruturado)
    with con.cursor().copy("COPY cap13_sintetico (id, v) "
                           "FROM STDIN WITH (FORMAT BINARY)") as cp:
        cp.set_types(["int4", "vector"])
        for i, v in enumerate(vetores.astype(np.float32)):
            cp.write_row((i, v))
    consultas = gerar(gerador, opcoes.consultas, estruturado)
    sql = ("SELECT id FROM cap13_sintetico "
           "ORDER BY v <=> %s LIMIT 10")

    def rodar() -> tuple[list[set[int]], float]:
        inicio = time.perf_counter()
        achados = [{i for (i,) in con.execute(sql, (q,))}
                   for q in consultas]
        ms = (time.perf_counter() - inicio) * 1000 / len(consultas)
        return achados, ms

    exatos, ms_exato = rodar()
    tipo = "estruturados" if estruturado else "aleatórios"
    print(f"{opcoes.linhas} vetores {tipo} de {DIM} dimensões")
    print(f"busca exata: {ms_exato:6.1f} ms por consulta")
    inicio = time.perf_counter()
    con.execute("CREATE INDEX ON cap13_sintetico "
                "USING hnsw (v vector_cosine_ops)")
    print(f"índice HNSW criado em "
          f"{time.perf_counter() - inicio:.0f} s")
    for ef in (10, 40, 100, 200):
        con.execute("SELECT set_config('hnsw.ef_search', %s,"
                    " false)", (str(ef),))
        achados, ms = rodar()
        recall = np.mean([len(a & e) / 10
                          for a, e in zip(achados, exatos)])
        print(f"ef_search={ef:<4d} recall@10={recall:.2f} "
              f"{ms:6.1f} ms por consulta")
    con.execute("DROP TABLE cap13_sintetico")


if __name__ == "__main__":
    main()
