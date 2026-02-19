"""
Interfaz de Chat con Streamlit para el Agente DATAPATH
"""
import streamlit as st
import requests
import json
from typing import List, Dict

# Configuración de la página
st.set_page_config(
    page_title="DATAPATH Chatbot",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# URL de la API (ajustar según configuración)
API_URL = "http://localhost:8000"

# Estilos CSS personalizados
st.markdown("""
<style>
    .main {
        background-color: #f5f5f5;
    }
    .stChatMessage {
        background-color: white;
        border-radius: 10px;
        padding: 10px;
        margin: 5px 0;
    }
    .chat-header {
        text-align: center;
        padding: 20px 0;
        color: #1f1f1f;
    }
    .status-ok {
        color: #00cc00;
        font-weight: bold;
    }
    .status-error {
        color: #ff0000;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


def verificar_api() -> bool:
    """
    Verifica si la API está disponible
    """
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def enviar_mensaje(mensaje: str) -> Dict:
    """
    Envía un mensaje a la API y obtiene la respuesta
    
    Args:
        mensaje: Texto del mensaje del usuario
        
    Returns:
        Diccionario con la respuesta de la API
    """
    try:
        response = requests.post(
            f"{API_URL}/chat",
            json={"message": mensaje},
            timeout=120  # Timeout de 2 minutos para consultas complejas
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "response": f"Error del servidor: {response.status_code}",
                "success": False,
                "error": response.text
            }
    except requests.exceptions.Timeout:
        return {
            "response": "La consulta tomó demasiado tiempo. Por favor, intenta de nuevo.",
            "success": False,
            "error": "Timeout"
        }
    except requests.exceptions.ConnectionError:
        return {
            "response": "No se pudo conectar con el servidor. Asegúrate de que la API esté ejecutándose.",
            "success": False,
            "error": "Connection Error"
        }
    except Exception as e:
        return {
            "response": f"Error inesperado: {str(e)}",
            "success": False,
            "error": str(e)
        }


def main():
    """
    Función principal de la interfaz Streamlit
    """
    # Header
    st.markdown("<div class='chat-header'>", unsafe_allow_html=True)
    st.title("🤖 DATAPATH Chatbot")
    st.markdown("*Asistente inteligente con acceso a la base de conocimientos*")
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Verificar estado de la API
    with st.sidebar:
        st.header("⚙️ Configuración")
        
        # Estado de la API
        st.subheader("Estado del Servidor")
        api_status = verificar_api()
        
        if api_status:
            st.markdown("<p class='status-ok'>🟢 API Online</p>", unsafe_allow_html=True)
        else:
            st.markdown("<p class='status-error'>🔴 API Offline</p>", unsafe_allow_html=True)
            st.warning("⚠️ La API no está disponible. Inicia el servidor con: `python Backend/api.py`")
        
        st.markdown("---")
        st.markdown(f"**URL de la API:**  \n`{API_URL}`")
        
        # Botón para limpiar historial
        if st.button("🗑️ Limpiar conversación"):
            st.session_state.messages = []
            st.rerun()
    
    # Inicializar el historial de mensajes en session_state
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Mostrar mensaje de bienvenida si no hay mensajes
    if len(st.session_state.messages) == 0:
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown("""
            ¡Hola! 👋 Soy el asistente de DATAPATH.
            
            Puedo ayudarte con información sobre:
            - Programas de DATAPATH
            - Docentes y cursos
            - Cualquier otra información en nuestra base de conocimientos
            
            ¿En qué puedo ayudarte hoy?
            """)
    
    # Mostrar historial de mensajes
    for message in st.session_state.messages:
        avatar = "👤" if message["role"] == "user" else "🤖"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])
    
    # Input del usuario
    if prompt := st.chat_input("Escribe tu pregunta aquí..."):
        # Verificar que la API esté disponible
        if not verificar_api():
            st.error("❌ La API no está disponible. Por favor, inicia el servidor backend primero.")
            st.info("Ejecuta: `python Backend/api.py` en una terminal")
            return
        
        # Agregar mensaje del usuario al historial
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })
        
        # Mostrar mensaje del usuario
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)
        
        # Mostrar mensaje del asistente con indicador de carga
        with st.chat_message("assistant", avatar="🤖"):
            message_placeholder = st.empty()
            message_placeholder.markdown("🤔 Pensando...")
            
            # Enviar mensaje a la API
            respuesta_api = enviar_mensaje(prompt)
            
            if respuesta_api.get("success", False):
                # Mostrar respuesta exitosa
                respuesta_texto = respuesta_api["response"]
                message_placeholder.markdown(respuesta_texto)
                
                # Agregar al historial
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": respuesta_texto
                })
            else:
                # Mostrar error
                error_msg = f"❌ Error: {respuesta_api.get('response', 'Error desconocido')}"
                message_placeholder.markdown(error_msg)
                
                # Agregar al historial
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })


if __name__ == "__main__":
    main()
