import os
import numpy as np
from dotenv import load_dotenv
from supabase import create_client, Client
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

# Cargar variables de entorno
load_dotenv()

class AgenteDatapathDinámico:
    def __init__(self):
        # 1. Configuración de API Key (Leemos tu variable específica)
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("❌ No se encontró GEMINI_API_KEY en el .env")

        # 2. Inicialización de Modelos (Gemini 2.0/2.5 y Embeddings)
        print("🔌 Conectando con Google Gemini...")
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/gemini-embedding-001", 
            google_api_key=self.api_key, 
            output_dimensionality=768
        )
        
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            temperature=0,
            google_api_key=self.api_key
        )

        # 3. Conexión con Supabase
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_SERVICE_KEY")
        self.supabase: Client = create_client(url, key)

    def consultar(self, pregunta: str):
        print(f"🔍 Procesando pregunta: {pregunta}")
        
        # A. Generar Vector de la pregunta
        vector = self.embeddings.embed_query(pregunta)
        
        # B. Búsqueda Vectorial en Supabase vía RPC
        # IMPORTANTE: El nombre del RPC debe coincidir con el que creaste en Supabase
        try:
            res = self.supabase.rpc("match_documents_langchain_asistente_de_ventas", {
                "query_embedding": vector,
                "match_count": 25,
                "filter": {}
            }).execute()
        except Exception as e:
            return f"❌ Error al consultar la base de datos: {str(e)}"

        if not res.data:
            return "Lo siento, no encontré información relacionada en mis manuales."

        # C. Unir el contenido recuperado
        # Ajustamos a 'content' o 'retrieved_content' según lo que devuelva tu RPC
        contexto_unido = "\n\n".join([doc.get('content', doc.get('retrieved_content', '')) for doc in res.data])

        # D. Definir el Prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Eres el Asistente Experto de DATAPATH. 
            Tu misión es extraer información detallada del contexto proporcionado.
            
            INSTRUCCIÓN DE FLUJO:
            - Revisa el contexto de principio a fin.
            - Si encuentras una lista que parece continuar en distintos párrafos, únelas de forma lógica.
            - No omitas ningún nombre, programa o detalle técnico que aparezca.
            - Responde de forma completa basándote en la totalidad del contexto.
            - Si la respuesta no está en el contexto, indica amigablemente que no tienes esa información específica."""),
            ("human", "Contexto:\n{context}\n\nPregunta: {question}")
        ])

        # E. Ejecutar Cadena (Chain)
        chain = prompt | self.llm | StrOutputParser()
        
        return chain.invoke({"context": contexto_unido, "question": pregunta})

# --- FUNCIÓN PARA MANTENER COMPATIBILIDAD CON api.py ---
def crear_agente_react():
    """
    Función puente para que tu api.py no necesite cambios mayores.
    Devuelve una instancia con un método 'invoke' compatible.
    """
    class AgenteWrapper:
        def __init__(self):
            self.agente = AgenteDatapathDinámico()
        
        def invoke(self, input_data):
            # Recibe {"input": "pregunta"} y devuelve {"output": "respuesta"}
            query = input_data.get("input", "")
            respuesta = self.agente.consultar(query)
            return {"output": respuesta}

    return AgenteWrapper()

if __name__ == "__main__":
    try:
        agente = AgenteDatapathDinámico()
        resultado = agente.consultar('¿Quiénes son los docentes de Datapath?')
        print(f"\n🤖 Respuesta:\n{resultado}")
    except Exception as e:
        print(f"💥 Error: {e}")