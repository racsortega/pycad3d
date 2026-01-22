"""
AI Agent example for PyCAD3D.

This example demonstrates how to use the AI agent to analyze CAD parts
through natural language conversation.

Requirements:
- ANTHROPIC_API_KEY environment variable must be set
- langchain, langchain-anthropic, and langgraph must be installed
"""

import os


def main():
    # Check for API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable not set.")
        print("\nTo run this example:")
        print("  1. Get an API key from https://console.anthropic.com/")
        print("  2. Set the environment variable:")
        print("     export ANTHROPIC_API_KEY=your-api-key")
        print("  3. Run this script again")
        return

    try:
        from pycad3d.agent import CADAgentOrchestrator
    except ImportError as e:
        print(f"Error: {e}")
        print("\nMake sure to install the required dependencies:")
        print("  pip install langchain langchain-anthropic langgraph")
        return

    # Create the agent
    print("Initializing CAD Analysis Agent...")
    agent = CADAgentOrchestrator()
    print("Agent ready!\n")

    # Example conversations
    conversations = [
        "What can you help me with?",
        # Uncomment the following lines if you have a STEP file:
        # "Load the file bracket.step",
        # "What are the dimensions of this part?",
        # "How many holes does it have?",
        # "What is the distance between HOLE_1 and HOLE_2?",
    ]

    for message in conversations:
        print(f"[User] {message}")
        response = agent.chat(message)
        print(f"[Assistant] {response}\n")


def interactive_example():
    """Run an interactive chat session."""
    import os

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable not set.")
        return

    try:
        from pycad3d.agent import CADAgentOrchestrator
    except ImportError as e:
        print(f"Error: {e}")
        return

    print("Initializing CAD Analysis Agent...")
    agent = CADAgentOrchestrator()
    print("Agent ready!")
    print("Type 'quit' to exit.\n")

    while True:
        try:
            user_input = input("[You] > ").strip()
            if user_input.lower() in ["quit", "exit", "q"]:
                print("Goodbye!")
                break

            if not user_input:
                continue

            response = agent.chat(user_input)
            print(f"[Assistant] {response}\n")

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_example()
    else:
        main()
