import time
import httpx

BASE_URL = "http://localhost:8000"

def testar_fluxo_cache():
    with httpx.Client(base_url=BASE_URL) as client:
        print("1. Cadastrando um livro inicial...")
        livro_1 = {
            "titulo": "Arquitetura Limpa",
            "autor": "Robert C. Martin",
            "ano": 2019,
            "categoria": "Engenharia de Software"
        }
        resp_post = client.post("/adicionar_livros/", json=livro_1)
        print(f"   Status POST: {resp_post.status_code} | Resposta: {resp_post.json()}\n")

        print("2. Primeira busca (Cache Miss - deve ir ao Banco de Dados)...")
        inicio = time.perf_counter()
        resp_get1 = client.get("/livros")
        tempo_db = (time.perf_counter() - inicio) * 1000
        fonte_1 = resp_get1.headers.get("X-Cache-Source", "N/A")
        print(f"   Fonte: {fonte_1} | Tempo: {tempo_db:.2f} ms\n")

        print("3. Segunda busca (Cache Hit - deve vir direto do Redis)...")
        inicio = time.perf_counter()
        resp_get2 = client.get("/livros")
        tempo_redis = (time.perf_counter() - inicio) * 1000
        fonte_2 = resp_get2.headers.get("X-Cache-Source", "N/A")
        print(f"   Fonte: {fonte_2} | Tempo: {tempo_redis:.2f} ms\n")

        print("4. Verificando o conteúdo atual no endpoint /debug/redis...")
        resp_debug = client.get("/debug/redis")
        print(f"   Cache atual: {resp_debug.json()}\n")

        print("5. Cadastrando segundo livro para testar invalidação do cache...")
        livro_2 = {
            "titulo": "Designing Data-Intensive Applications",
            "autor": "Martin Kleppmann",
            "ano": 2017,
            "categoria": "Sistemas Distribuídos"
        }
        client.post("/adicionar_livros/", json=livro_2)

        resp_debug_pos = client.get("/debug/redis")
        print(f"   Cache após invalidação (deve estar vazio): {resp_debug_pos.json()}\n")

        print("6. Nova busca após invalidação (repopula o cache)...")
        inicio = time.perf_counter()
        resp_get3 = client.get("/livros")
        tempo_repopulacao = (time.perf_counter() - inicio) * 1000
        print(f"   Fonte: {resp_get3.headers.get('X-Cache-Source', 'N/A')} | Tempo: {tempo_repopulacao:.2f} ms")
        print(f"   Total de livros retornados: {resp_get3.json()['total']}")

if __name__ == "__main__":
    testar_fluxo_cache()