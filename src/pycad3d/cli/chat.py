"""Interactive chat CLI for the CAD agent."""

import os
import sys
from typing import Optional

try:
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.prompt import Prompt

    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

try:
    from dotenv import load_dotenv

    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False


def print_welcome():
    """Print welcome message."""
    if RICH_AVAILABLE:
        console = Console()
        console.print(
            Panel(
                "[bold cyan]PyCAD3D - CAD Analysis Chat[/bold cyan]\n\n"
                "Chat with an AI assistant to analyze CAD files.\n"
                "Commands: [yellow]/load <file>[/yellow], [yellow]/info[/yellow], "
                "[yellow]/features[/yellow], [yellow]/quit[/yellow]",
                title="Welcome",
                border_style="cyan",
            )
        )
    else:
        print("=" * 50)
        print("PyCAD3D - CAD Analysis Chat")
        print("=" * 50)
        print("\nChat with an AI assistant to analyze CAD files.")
        print("Commands: /load <file>, /info, /features, /quit")
        print()


def print_response(response: str):
    """Print agent response."""
    if RICH_AVAILABLE:
        console = Console()
        console.print(Panel(Markdown(response), title="Assistant", border_style="green"))
    else:
        print(f"\n[Assistant]\n{response}\n")


def print_error(message: str):
    """Print error message."""
    if RICH_AVAILABLE:
        console = Console()
        console.print(f"[red]Error: {message}[/red]")
    else:
        print(f"Error: {message}", file=sys.stderr)


def get_input() -> str:
    """Get user input."""
    if RICH_AVAILABLE:
        return Prompt.ask("[bold blue]You[/bold blue]")
    else:
        return input("[You] > ")


def run_chat(model: str = "claude-sonnet-4-20250514", api_key: Optional[str] = None):
    """Run the interactive chat loop."""
    # Load environment variables
    if DOTENV_AVAILABLE:
        load_dotenv()

    # Get API key
    if api_key is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")

    if not api_key:
        print_error(
            "No Anthropic API key found. "
            "Set ANTHROPIC_API_KEY environment variable or create a .env file."
        )
        return 1

    try:
        from pycad3d.agent.orchestrator import CADAgentOrchestrator
    except ImportError as e:
        print_error(f"Failed to import agent: {e}")
        print_error("Make sure langchain and langgraph are installed.")
        return 1

    print_welcome()

    try:
        if RICH_AVAILABLE:
            console = Console()
            console.print("[dim]Initializing agent...[/dim]")

        agent = CADAgentOrchestrator(model_name=model, api_key=api_key)

        if RICH_AVAILABLE:
            console.print("[dim]Agent ready![/dim]\n")
        else:
            print("Agent ready!\n")

    except Exception as e:
        print_error(f"Failed to initialize agent: {e}")
        return 1

    # Main chat loop
    while True:
        try:
            user_input = get_input().strip()

            if not user_input:
                continue

            # Handle commands
            if user_input.lower() in ["/quit", "/exit", "/q"]:
                print("Goodbye!")
                break

            if user_input.lower() == "/info":
                print(agent.get_part_summary())
                continue

            if user_input.lower() == "/reset":
                agent.reset()
                print("Conversation reset.")
                continue

            if user_input.lower() == "/help":
                print_welcome()
                continue

            if user_input.lower().startswith("/load "):
                filepath = user_input[6:].strip()
                user_input = f"Load the CAD file: {filepath}"

            if user_input.lower() == "/features":
                if not agent.has_part_loaded:
                    print_error("No part loaded. Use /load <filepath> first.")
                    continue
                user_input = "Detect all features in the current part"

            # Send to agent
            try:
                response = agent.chat(user_input)
                print_response(response)
            except Exception as e:
                print_error(f"Agent error: {e}")

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except EOFError:
            print("\nGoodbye!")
            break

    return 0


def main() -> int:
    """Main entry point for chat CLI."""
    import argparse

    parser = argparse.ArgumentParser(
        prog="pycad3d-chat",
        description="Interactive chat interface for CAD analysis",
    )
    parser.add_argument(
        "--model",
        default="claude-sonnet-4-20250514",
        help="Anthropic model to use",
    )
    parser.add_argument(
        "--api-key",
        help="Anthropic API key (or set ANTHROPIC_API_KEY env var)",
    )

    args = parser.parse_args()

    return run_chat(model=args.model, api_key=args.api_key)


if __name__ == "__main__":
    sys.exit(main())
