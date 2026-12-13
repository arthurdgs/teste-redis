# Esse arquivo serve para testar a conexão com o Redis e verificar se ele está funcionando corretamente.


import redis

r = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)

print("Conectado:", r.ping())

r.set("usuario", "Arthur")

print("Valor:", r.get("usuario"))
