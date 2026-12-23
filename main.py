from contextlib import asynccontextmanager
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict, TypeAdapter
from sqlalchemy import Column, Integer, String, select
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
import os
import json
import time

DATABASE_URL = "sqlite+aiosqlite:///./livros.db"
engine = create_async_engine(DATABASE_URL, echo=True)


class Base(DeclarativeBase):
    pass


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

r = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    decode_responses=True
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await r.aclose()

app = FastAPI(lifespan=lifespan)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session


class LivroCreate(BaseModel):
    titulo: str = Field(min_length=1, max_length=100)
    autor: str = Field(min_length=1, max_length=100)
    ano: int = Field(gt=0)
    categoria: str = Field(min_length=1, max_length=100)

# Schema de saída e cache (com ID)


class Livro(LivroCreate):
    id: int
    model_config = ConfigDict(from_attributes=True)


class LivroDB(Base):
    __tablename__ = "livros"
    id = Column(Integer, primary_key=True, autoincrement=True)
    titulo = Column(String, index=True)
    autor = Column(String, index=True)
    ano = Column(Integer)
    categoria = Column(String)


async def salvar_livros_redis(lista_livros):
    livros_dicionarios = [livro.model_dump()
                          for livro in lista_livros]  # Converte em dicionários

    livros_json = json.dumps(livros_dicionarios)  # Converte em String

    await r.set("livros", livros_json, ex=300)


async def deletar_livros_redis(chaves):
    
    await r.delete(chaves)


@app.post("/adicionar_livros/")
async def adicionar_livro(livro: LivroCreate, db: AsyncSession = Depends(get_db)):
    query = select(LivroDB).where(LivroDB.titulo == livro.titulo)
    busca = await db.execute(query)
    resultado = busca.scalars().first()

    if resultado:
        raise HTTPException(status_code=400, detail="Livro já cadastrado")

    novo_livro = LivroDB(
        titulo=livro.titulo,
        autor=livro.autor,
        ano=livro.ano,
        categoria=livro.categoria
    )

    db.add(novo_livro)
    await db.commit()
    await db.refresh(novo_livro)

    await deletar_livros_redis("livros")

    return {"message": "Livro cadastrado com sucesso"}


@app.get("/livros")
async def buscar_livros(page: int = 1, limit: int = 10, db: AsyncSession = Depends(get_db)):
    livros = []
    inicio = time.perf_counter()
    valores = await r.get("livros")
    if valores:
        origem = "Redis"
        dados = json.loads(valores)  # Converte em dicionário
        for l in dados:
            livros_pydantic = Livro.model_validate(l)
            livros.append(livros_pydantic)
        fim = time.perf_counter()

    # Caso não tenha nada no redis
    else:
        origem = "DB"
        query = select(LivroDB)
        busca = await db.execute(query)
        livros_db = busca.scalars().all()

        for l in livros_db:
            livro_pydantic = Livro.model_validate(l)
            livros.append(livro_pydantic)
        fim = time.perf_counter()
        
        await salvar_livros_redis(livros)
        

    if not livros:
        return {"message": "nenhum livro encontrado"}

    duracao = (fim - inicio) * 1000 
    livros.sort(key=lambda x: x.id)

    inicio = (page - 1) * limit
    fim = inicio + limit
    livros_paginados = livros[inicio:fim]

    return {
        "page": page,
        "limit": limit,
        "origem": origem,
        "tempo de busca": f"{duracao:.2f} MS",
        "total": len(livros),
        "livros": livros_paginados
    }


@app.get("/debug/redis")
async def debug_redis():
    valores = await r.get("livros")

    if valores:
        dicts = json.loads(valores)
        livros = [Livro.model_validate(item) for item in dicts]

    if not valores:
        raise HTTPException(
            status_code=400, detail="nenhum livro encontrado no redis")
    return {
        "total_livros_redis": len(livros),
        "Livros": livros

    }

@app.delete("/deletar_livro/{id_livro}")
async def deletar_livro(id_livro: int, db: AsyncSession = Depends(get_db)):
    query = select(LivroDB).where(LivroDB.id == id_livro)
    busca = await db.execute(query)
    resultado = busca.scalars().first()

    
    if not resultado:
        raise HTTPException(status_code = 404, detail = "Livro não encontrado")

    await db.delete(resultado) 
    await db.commit()
    await deletar_livros_redis("livros")

    return {"message": "Livro deletado com sucesso"}


