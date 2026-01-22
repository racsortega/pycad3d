"""Agent state definitions for LangGraph."""

from dataclasses import dataclass, field
from typing import Annotated, Any, Optional, Sequence

from pydantic import BaseModel, Field

try:
    from langchain_core.messages import BaseMessage
    from langgraph.graph.message import add_messages

    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    BaseMessage = Any
    add_messages = lambda x, y: y


class PartContext(BaseModel):
    """
    Context about the currently loaded CAD part.

    This is persisted across agent interactions to maintain
    awareness of the part being analyzed.
    """

    filepath: Optional[str] = None
    name: Optional[str] = None
    volume: Optional[float] = None
    area: Optional[float] = None
    center_of_mass: Optional[dict[str, float]] = None
    bounding_box: Optional[dict[str, float]] = None
    num_faces: Optional[int] = None
    num_edges: Optional[int] = None
    num_vertices: Optional[int] = None
    num_solids: Optional[int] = None

    # Feature information
    num_holes: Optional[int] = None
    num_fillets: Optional[int] = None
    num_chamfers: Optional[int] = None
    features_detected: bool = False

    class Config:
        arbitrary_types_allowed = True

    def summary(self) -> str:
        """Generate a human-readable summary."""
        if not self.filepath:
            return "No part loaded."

        lines = [
            f"Part: {self.name or 'unnamed'}",
            f"File: {self.filepath}",
        ]

        if self.volume is not None:
            lines.append(f"Volume: {self.volume:.2f} mm3")
        if self.area is not None:
            lines.append(f"Surface Area: {self.area:.2f} mm2")
        if self.center_of_mass:
            com = self.center_of_mass
            lines.append(f"Center of Mass: ({com.get('x', 0):.2f}, {com.get('y', 0):.2f}, {com.get('z', 0):.2f})")
        if self.bounding_box:
            bb = self.bounding_box
            lines.append(f"Bounding Box: {bb.get('size_x', 0):.2f} x {bb.get('size_y', 0):.2f} x {bb.get('size_z', 0):.2f} mm")

        if self.num_faces is not None:
            lines.append(f"Topology: {self.num_faces} faces, {self.num_edges} edges, {self.num_vertices} vertices")

        if self.features_detected:
            lines.append(f"Features: {self.num_holes or 0} holes, {self.num_fillets or 0} fillets, {self.num_chamfers or 0} chamfers")

        return "\n".join(lines)


class AgentState(BaseModel):
    """
    State for the CAD analysis agent.

    This state is passed through the LangGraph workflow and
    contains all information needed for the agent to operate.
    """

    # Conversation messages with add_messages reducer
    messages: Annotated[Sequence[BaseMessage], add_messages] = Field(default_factory=list)

    # Current part context
    part_context: Optional[PartContext] = None

    # Tool execution results
    last_tool_result: Optional[str] = None

    # Error tracking
    error_message: Optional[str] = None

    # Control flags
    should_continue: bool = True

    class Config:
        arbitrary_types_allowed = True

    def has_part_loaded(self) -> bool:
        """Check if a part is currently loaded."""
        return self.part_context is not None and self.part_context.filepath is not None
