from contextlib import asynccontextmanager
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import Column, Integer, String, select
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
import os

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

# Schema de entrada (sem ID, usado no POST)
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

async def salvar_livros_redis(livro_id: int, livro: Livro):
    await r.set(f"livro:{livro_id}", livro.model_dump_json(), ex=300)

async def deletar_livro_redis():
    chaves = [chave async for chave in r.scan_iter("livro:*")]
    if chaves:
        await r.delete(*chaves)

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

    await deletar_livro_redis()

    return {"message": "Livro cadastrado com sucesso"}

@app.get("/livros")
async def buscar_livros(page: int = 1, limit: int = 10, db: AsyncSession = Depends(get_db)):
    livros: list[Livro] = []
    chaves = [chave async for chave in r.scan_iter("livro:*")]

    if chaves:
        valores = await r.mget(chaves)
        for item in valores:
            if item:
                livros.append(Livro.model_validate_json(item))
    else:
        query = select(LivroDB)
        busca = await db.execute(query)
        resultado = busca.scalars().all()

        for l in resultado:
            livro_pydantic = Livro.model_validate(l)
            livros.append(livro_pydantic)
            await salvar_livros_redis(livro_pydantic.id, livro_pydantic)

    livros.sort(key=lambda x: x.id)

    inicio = (page - 1) * limit
    fim = inicio + limit
    livros_paginados = livros[inicio:fim]

    return {
        "page": page,
        "limit": limit,
        "total": len(livros),
        "livros": livros_paginados
    }


@app.get("/debug/redis")
async def debug_redis(db: AsyncSession = Depends(get_db)):
    livro_redis_debug  = []
    chaves = [chave async for chave in r.scan_iter("livro:*")]

    if chaves:
        valores = await r.mget(chaves)
        if valores: 
            for item in valores: 
                dados_convertidos = Livro.model_validate_json(item)
                livro_redis_debug.append(dados_convertidos)

    return {"Livros encontrados:": livro_redis_debug}

