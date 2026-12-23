# API de Livros com Cache Redis

Esta API tem como intuito servir como um acervo de livros e demonstrar na prática o padrão **Cache-Aside** utilizando **FastAPI**, **SQLAlchemy**, **Redis** e **Containers (Podman / Docker)** para reduzir a latência de consultas repetidas ao banco de dados.

## Funcionalidades e Endpoints

Estratégia adotada: **Cache-Aside** (leitura prioritária em memória e invalidação automática do cache após escrita).

### `POST /adicionar_livros/`
Valida os dados de entrada com **Pydantic** e persiste o novo livro no banco de dados SQLite. Após salvar, executa `deletar_livros_redis()` para invalidar o cache antigo e evitar dados desatualizados.

### `GET /livros`
Consulta primeiramente o **Redis**:
- **Cache Hit:** Se os livros estiverem em cache, retorna diretamente da memória sem consultar o banco de dados.
- **Cache Miss:** Caso não encontre no Redis (ou o TTL tenha expirado), consulta o banco de dados, salva o resultado no Redis via `salvar_livros_redis()` e retorna ao cliente.

### `GET /debug/redis`
Endpoint auxiliar para inspecionar os dados armazenados atualmente no cache do Redis (retorna apenas o conteúdo em cache).


### `DELETE /deletar_livros/`
Remove o Livro pelo ID e invalida o cache

---

## Como Executar o Projeto

### 1. Clone o repositório e entre na pasta do projeto
```bash
git clone https://github.com/arthurdgs/teste-redis.git
cd teste-redis
```

### 2. Suba os containers (API + Redis)
```bash
# Usando Podman:
podman compose up -d --build

# Ou usando Docker:
docker compose up -d --build
```

### 3. Verifique se os containers estão no ar
```bash
podman ps
    ou 
docker ps
```

### 4. Acesse a documentação da API
Abra no navegador: `http://localhost:8000/docs`

---

## Como Testar o Funcionamento do Cache via Curl

```
POST/ADICIONAR_LIVROS

curl -i -X POST "http://127.0.0.1:8000/adicionar_livros/" \
  -H "Content-Type: application/json" \
  -d '{
    "titulo": "Dom Casmurro",
    "autor": "Machado de Assis",
    "ano": 1899,
    "categoria": "Romance"
  }'


GET/LIVROS 

curl -i "http://127.0.0.1:8000/livros?page=1&limit=10"

GET/DEBUG/REDIS

curl -i "http://127.0.0.1:8000/debug/redis" 

DELETE/DELETAR_LIVROS/{ID_LIVRO}

curl -i -X DELETE "http://127.0.0.1:8000/deletar_livro/1"

