"""LangGraph orchestrator for the CAD analysis agent."""

from typing import Any, Optional, Sequence

try:
    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, BaseMessage
    from langgraph.graph import StateGraph, END
    from langgraph.prebuilt import ToolNode

    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False

from pycad3d.agent.state import AgentState, PartContext
from pycad3d.agent.memory import ConversationMemory
from pycad3d.agent.prompts.system import get_system_prompt


def create_tools() -> list:
    """Create the list of tools available to the agent."""
    from pycad3d.agent.tools.load_part import load_part_tool
    from pycad3d.agent.tools.properties import get_properties_tool
    from pycad3d.agent.tools.measure import measure_distance_tool, measure_face_distance_tool
    from pycad3d.agent.tools.features import detect_features_tool

    return [
        load_part_tool,
        get_properties_tool,
        measure_distance_tool,
        measure_face_distance_tool,
        detect_features_tool,
    ]


def create_agent(
    model_name: str = "claude-sonnet-4-20250514",
    temperature: float = 0.0,
    api_key: Optional[str] = None,
):
    """
    Create the CAD analysis agent using LangGraph.

    Args:
        model_name: Anthropic model to use.
        temperature: Temperature for generation.
        api_key: Anthropic API key. If None, uses ANTHROPIC_API_KEY env var.

    Returns:
        Compiled LangGraph agent.
    """
    if not LANGGRAPH_AVAILABLE:
        raise ImportError(
            "LangGraph and LangChain are required. "
            "Install with: pip install langchain langchain-anthropic langgraph"
        )

    # Create tools
    tools = create_tools()

    # Create model with tools bound
    model_kwargs = {
        "model": model_name,
        "temperature": temperature,
    }
    if api_key:
        model_kwargs["api_key"] = api_key

    model = ChatAnthropic(**model_kwargs)
    model_with_tools = model.bind_tools(tools)

    # Define the function that calls the model
    def call_model(state: AgentState) -> dict:
        """Call the model and return the response."""
        system_message = SystemMessage(content=get_system_prompt(state.part_context))
        messages = [system_message] + list(state.messages)

        response = model_with_tools.invoke(messages)

        return {"messages": [response]}

    # Define the function that decides whether to continue
    def should_continue(state: AgentState) -> str:
        """Determine whether to continue to tools or end."""
        last_message = state.messages[-1]

        # If there are tool calls, route to tools
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"

        # Otherwise, end
        return END

    # Create the graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", ToolNode(tools))

    # Set entry point
    workflow.set_entry_point("agent")

    # Add edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            END: END,
        },
    )
    workflow.add_edge("tools", "agent")

    # Compile
    return workflow.compile()


class CADAgentOrchestrator:
    """
    High-level orchestrator for the CAD analysis agent.

    Provides a simple chat interface and manages conversation state.
    """

    def __init__(
        self,
        model_name: str = "claude-sonnet-4-20250514",
        temperature: float = 0.0,
        api_key: Optional[str] = None,
    ):
        """
        Initialize the orchestrator.

        Args:
            model_name: Anthropic model to use.
            temperature: Temperature for generation.
            api_key: Anthropic API key. If None, uses ANTHROPIC_API_KEY env var.
        """
        if not LANGGRAPH_AVAILABLE:
            raise ImportError(
                "LangGraph and LangChain are required. "
                "Install with: pip install langchain langchain-anthropic langgraph"
            )

        self.agent = create_agent(model_name, temperature, api_key)
        self.memory = ConversationMemory()
        self.state = AgentState()

    def chat(self, message: str) -> str:
        """
        Send a message to the agent and get a response.

        Args:
            message: User message.

        Returns:
            Agent response as string.
        """
        # Add user message to memory
        self.memory.add_user_message(message)

        # Create input state
        input_state = AgentState(
            messages=[HumanMessage(content=message)],
            part_context=self.state.part_context,
        )

        # Run the agent
        result = self.agent.invoke(input_state)

        # Extract response
        response_messages = result.get("messages", [])
        if response_messages:
            last_message = response_messages[-1]
            if isinstance(last_message, AIMessage):
                response_text = last_message.content
            else:
                response_text = str(last_message)
        else:
            response_text = "No response generated."

        # Update memory
        self.memory.add_assistant_message(response_text)

        # Update state with new context if part was loaded
        self._update_part_context()

        return response_text

    def _update_part_context(self) -> None:
        """Update part context from loaded shape."""
        from pycad3d.agent.tools.load_part import get_loaded_shape

        shape = get_loaded_shape()
        if shape is not None:
            summary = shape.summary()
            self.state.part_context = PartContext(
                filepath=summary.get("filepath"),
                name=summary.get("name"),
                volume=summary.get("volume"),
                area=summary.get("area"),
                center_of_mass=summary.get("center_of_mass"),
                bounding_box=summary.get("bounding_box"),
                num_faces=summary.get("topology", {}).get("faces"),
                num_edges=summary.get("topology", {}).get("edges"),
                num_vertices=summary.get("topology", {}).get("vertices"),
                num_solids=summary.get("topology", {}).get("solids"),
            )

    def reset(self) -> None:
        """Reset the conversation and state."""
        from pycad3d.agent.tools.load_part import set_loaded_shape
        from pycad3d.agent.tools.measure import set_detected_features

        self.memory.clear()
        self.state = AgentState()
        set_loaded_shape(None)
        set_detected_features(None)

    @property
    def has_part_loaded(self) -> bool:
        """Check if a part is currently loaded."""
        return self.state.has_part_loaded()

    def get_part_summary(self) -> str:
        """Get a summary of the current part."""
        if self.state.part_context:
            return self.state.part_context.summary()
        return "No part loaded."
