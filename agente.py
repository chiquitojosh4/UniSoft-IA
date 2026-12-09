
from agno.agent import Agent
from agno.models.ollama import Ollama

# Crear nuestro primer agente de inteligencia artificial
agente = Agent(
    name="Tutor de Programacion",
    model=Ollama(id="qwen2.5:1.5b"),
    instructions=[
        "Eres un profesor de programacion e inteligencia artificial.",
        "Explica los conceptos de forma sencilla y clara.",
        "Utiliza ejemplos de Python cuando sea necesario.",
        "Responde siempre en español."
    ],
    markdown=True
)

# Probar nuestro agente
agente.print_response(
    "Hola, soy estudiante de Software. Explicame que es Python.",
    stream=True
)
