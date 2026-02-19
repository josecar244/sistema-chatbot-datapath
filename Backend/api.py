"""
API REST para el Agente ReAct - DATAPATH
Expone el agente mediante endpoints HTTP para consumo del frontend
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn
from fastapi import FastAPI, Request, HTTPException

# Importar el agente desde agente_react.py
from agente_react import crear_agente_react

# Instancia global del agente
agente = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el ciclo de vida de la aplicación"""
    # Startup
    global agente
    print("🚀 Iniciando servidor API...")
    print("⏳ Cargando agente ReAct...")
    try:
        agente = crear_agente_react()
        print("✅ Agente cargado exitosamente!")
    except Exception as e:
        print(f"❌ Error al cargar agente: {e}")
        raise
    
    yield
    
    # Shutdown (si necesitas limpiar recursos)
    print("👋 Cerrando servidor...")

# Inicializar FastAPI con lifespan
app = FastAPI(
    title="DATAPATH Chatbot API",
    description="API para el agente ReAct de DATAPATH",
    version="1.0.0",
    lifespan=lifespan
)

# Configurar CORS para permitir peticiones desde Streamlit
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*", "https://v0-datapath-chatbot-interface-pi.vercel.app"],  # En producción, especifica el dominio de Streamlit
    allow_credentials=True, # Permite cookies/autenticación
    allow_methods=["*"], # Permite todos los métodos HTTP
    allow_headers=["*"], # Permite todos los headers
)

# Modelo para la petición
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None  # Para futuras implementaciones con historial

# Modelo para la respuesta
class ChatResponse(BaseModel):
    response: str
    success: bool
    error: Optional[str] = None


@app.get("/")
async def root():
    """Endpoint raíz para verificar que la API está funcionando"""
    return {
        "message": "DATAPATH Chatbot API está funcionando",
        "version": "1.0.0",
        "status": "online"
    }

@app.get("/health")
async def health():
    """Endpoint de salud para monitoreo"""
    return {
        "status": "healthy",
        "agente_loaded": agente is not None
    }

@app.post("/chat")
async def chat(request: Request):
    try:
        body = await request.json()
        pregunta = body.get("message") or body.get("input") or body.get("content")
        
        # Validación de mensaje vacío
        if not pregunta and "messages" in body:
            pregunta = body["messages"][-1].get("content")

        if not pregunta or pregunta.strip() == "":
            return {
                "response": "No recibí ninguna pregunta válida.",
                "success": False,
                "error": "Empty prompt"
            }

        print(f"💬 Nueva consulta: {pregunta}")

        # Invocación del Agente
        if agente:
            resultado = agente.invoke({"input": pregunta})
            
            # --- CORRECCIÓN CLAVE AQUÍ ---
            # Enviamos la estructura exacta que app.py espera:
            return {
                "response": resultado["output"], # El texto de la IA
                "success": True,                 # La bandera de éxito
                "error": None
            }
        else:
            return {
                "response": "Error: El agente no se inicializó.",
                "success": False,
                "error": "Agent not initialized"
            }

    except Exception as e:
        print(f"❌ Error al procesar mensaje: {e}")
        return {
            "response": f"Hubo un error interno.",
            "success": False,
            "error": str(e)
        }

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Endpoint para streaming (futuro)
    Actualmente devuelve la respuesta completa
    """
    # Por ahora, redirigir al endpoint normal
    return await chat(request)


if __name__ == "__main__":
    # Ejecutar el servidor
    print("\n" + "="*60)
    print("🚀 Iniciando servidor FastAPI...")
    print("="*60)
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        log_level="info"
    )
