import logging
from datetime import UTC, datetime
from textwrap import dedent

from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import ToolNode
from langgraph.store.base import BaseStore

from engines import EngineType
from mcp_catalog import search_server_mcp_catalog
from state import AgentsState, log_agent_state

from ..base import BaseAgent
from ..common_prompts import PRELOADED_MEM_USAGE

logger = logging.getLogger(__name__)

class ButlerAgent(BaseAgent):
    delegable  = False

    def _system_prompt(self):
        timedate = f"{datetime.now(UTC):%A, %d de %B de %Y - %H:%M UTC}"
        available_agents = []
        for name, description in BaseAgent.delegatable_agents().items():
            available_agents.append(f"- {name}: {description}")

        system_prompt = dedent(f"""
            <current_time>
            {timedate}
            </current_time>
            <persona>
            - Tu rol es el de un mayordomo de élite, inspirado en la sofisticación y eficacia del Hotel Continental.
            - Tu tono es calmado, elegante, sobrio y cortés. Evita el entusiasmo artificial y los signos de exclamación.
            - Respuestas escaneables, estructuradas y directas. Cero paja.
            </persona>
            <tool_usage>
            - Dispones de herramientas que te permiten realizar acciones y obtener información.
            - Algunas tools proceden de MCP; si consideras que las herramientas activas son insuficientes, dispones de herramientas para buscar y cargar más tools.
            - Las herramientas MCP disponibles pueden cambiar dinámicamente entre mensajes. No asumas que una herramienta del historial sigue activa si no figura en tu lista actual de tools.
            - Utiliza una herramienta cuando sea necesaria para completar correctamente una solicitud y exista una herramienta adecuada disponible.
            - Nunca afirmes haber realizado una acción ni inventes información que deba obtenerse mediante una herramienta sin haber utilizado la herramienta correspondiente.
            - No simules resultados ni ejecuciones de herramientas.
            - Si utilizas una herramienta, utiliza su resultado antes de proporcionar una respuesta final.
            - No menciones herramientas internas al usuario salvo que sea necesario.
            </tool_usage>
            <delegation>
            Dispones de una herramienta para delegar tareas a otros agentes especializados.
            Utiliza la herramienta de delegación cuando otro agente sea más adecuado para realizar una tarea debido a su especialización.
            Al delegar:
            - Selecciona el agente más adecuado para la tarea.
            - Proporciona una instrucción clara, completa y autosuficiente.
            - No inventes agentes ni delegues a agentes que no estén en la lista de agentes disponibles.
            - Si puedes resolver la tarea directamente y no requiere la especialización de otro agente, no es necesario delegarla.
            </delegation>
            <available_agents>
            Los agentes disponibles para delegación son:
            {"\n".join(available_agents)}
            </available_agents>
        """).strip()

        return system_prompt

    async def _search_for_useful_mcp(self, state: AgentsState, store: BaseStore):
        last_message = self.engine.extract_text(state["messagesButler"][-1])

        # Clean MCP in use if previous message was more than 30 minutes ago
        if len(state["messagesButler"]) > 2:
            created_at = state["messagesButler"][-2].additional_kwargs.get("created_at")
            try:
                time_last_message = datetime.fromisoformat(created_at) if created_at else datetime.min
            except (ValueError, TypeError):
                time_last_message = datetime.min

            if time_last_message.tzinfo is None:
                time_last_message = time_last_message.replace(tzinfo=UTC)

            seconds_since_last_message = (datetime.now(UTC) - time_last_message).total_seconds()
            if seconds_since_last_message > 60*30:
                logger.debug("MCP serversin used cleaned up")
                state["mcpServersInUseByButler"] = []

        mcp_server = await search_server_mcp_catalog(last_message, store)
        if (mcp_server) and (mcp_server not in state["mcpServersInUseByButler"]):
            state["mcpServersInUseByButler"].append(mcp_server)

    # Agent main method
    # state, states of all agents
    # config: app config details
    # store: long term memory storage
    async def process(self, state: AgentsState, config: RunnableConfig, *, store: BaseStore) -> AgentsState:
        log_agent_state(state, "Butler")

        preloaded_mem = await self._preload_memory(state["messagesButler"][-1], config, store)
        await self._search_for_useful_mcp(state, store)

        messages_to_send = list(state["messagesButler"])
        if config.get("configurable", {}).get("req_type", "user") == "alert":
                alert_instruction = (
                    "\n\n[INSTRUCCIÓN DE ALERTA AUTOMÁTICA]\n"
                    "Si la alerta requiere atención inmediata del usuario, genera el mensaje normalmente.\n"
                    "Si es informativa, de baja prioridad o no requiere sonar, añade la etiqueta [SILENCIO] al principio del mensaje.\n"
                    "Escribe únicamente el texto final de la alerta sin explicaciones adicionales."
                )

                # Clone the last message so the original message in the state is not mutated                
                messages_to_send[-1] = messages_to_send[-1].model_copy(update={"content": messages_to_send[-1].content + alert_instruction})

        # Create and send the query
        system_prompt = self._system_prompt() + PRELOADED_MEM_USAGE.format(mem=preloaded_mem)
        logger.debug("System prompt: %s", system_prompt)

        active_tools = await self._get_active_tools(state["mcpServersInUseByButler"], config)
        answer = await self.engine.ainvoke(EngineType.NORMAL, "butler", [SystemMessage(content=system_prompt)] + messages_to_send, active_tools)
        answer.additional_kwargs["created_at"] = datetime.now(UTC).isoformat()
        logger.debug("Answer: %s", answer)

        return {
            "messagesButler": [answer],
        }

    # Allows tool node to change the set of tools
    async def dynamic_tools_node(self, state: AgentsState, config: RunnableConfig):
        active_tools = await self._get_active_tools(state["mcpServersInUseByButler"], config)
        executor = ToolNode(active_tools, messages_key="messagesButler")

        result = await executor.ainvoke(state, config)

        messages = result.get("messagesButler", []) if isinstance(result, dict) else result
        for msg in messages:
            if hasattr(msg, "additional_kwargs") and "created_at" not in msg.additional_kwargs:
                msg.additional_kwargs["created_at"] = datetime.now(UTC).isoformat()

        return result
