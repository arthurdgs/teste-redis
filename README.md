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

---

## Como Executar o Projeto

### 1. Clone o repositório e entre na pasta do projeto
```bash
git clone https://github.com/arthurdgs/teste-redis.git
cd livros_redis

### 2. Suba os containers (API + Redis)
    podman compose up -d --build 
    docker compose up -d --build 

### 3. Verifique se os containers estão no ar
    podman ps
    docker ps 

### 4. Para acessar a documentação da API 
    http://localhost:8000/docs


## Como testar o funcionamento do cache 

### 1. Via script Python
    Execute: python test_redis.py 

### 2. Via Curl 
    curl -X POST "http://localhost:8000/adicionar_livros/" \
     -H "Content-Type: application/json" \
     -d '{"titulo": "Clean Code", "autor": "Robert C. Martin", "ano": 2008, "categoria": "Tecnologia"}'

### 3. Verificar o conteúdo salvo no redis
    curl "http://localhost:8000/debug/redis"