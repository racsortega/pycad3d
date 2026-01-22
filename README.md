# PyCAD3D

Python CAD analysis tool with AI agent for mechanical engineering tasks.

PyCAD3D combines OpenCASCADE geometric capabilities with an AI-powered conversational interface, allowing engineers to analyze 3D CAD parts through natural language.

## Features

- **CAD File Support**: Load STEP, IGES, and STL files
- **Geometric Analysis**: Calculate volume, surface area, center of mass, bounding box
- **Feature Detection**: Identify holes (through/blind), fillets, and chamfers
- **Distance Measurement**: Measure distances between features
- **AI Agent**: Natural language interface for CAD analysis using Claude

## Installation

### Prerequisites

PyCAD3D requires `pythonocc-core`, which provides Python bindings to OpenCASCADE (a C++ CAD kernel). This library is **not available via pip** and must be installed via conda.

#### 1. Install Miniconda (if you don't have conda)

**Windows:**

Option A - Download installer:
1. Download from: https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe
2. Run the installer and follow the prompts
3. Open "Anaconda Prompt" from the Start menu

Option B - Using PowerShell:
```powershell
# Download
Invoke-WebRequest -Uri "https://repo.anaconda.com/miniconda/Miniconda3-latest-Windows-x86_64.exe" -OutFile "miniconda.exe"

# Install (silent mode)
Start-Process -Wait -FilePath ".\miniconda.exe" -ArgumentList "/S /D=C:\miniconda3"

# Add to PATH (restart terminal after this)
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";C:\miniconda3;C:\miniconda3\Scripts", "User")
```

Option C - Using winget:
```powershell
winget install Anaconda.Miniconda3
```

**Linux:**
```bash
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3-latest-Linux-x86_64.sh
source ~/.bashrc
```

**macOS:**
```bash
curl -O https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-x86_64.sh
bash Miniconda3-latest-MacOSX-x86_64.sh
source ~/.zshrc
```

#### 2. Create conda environment and install pythonocc

```bash
# Create a new conda environment
conda create -n pycad3d python=3.11 -y
conda activate pycad3d

# Install pythonocc-core (this may take a few minutes)
conda install -c conda-forge pythonocc-core=7.9.0 -y
```

### Install PyCAD3D

```bash
# Clone the repository
git clone https://github.com/your-repo/pycad3d.git
cd pycad3d

# Install in development mode
pip install -e .

# Or install with dev dependencies
pip install -e ".[dev]"
```

### Environment Setup

For the AI agent, you need an Anthropic API key:

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your API key
# ANTHROPIC_API_KEY=your-api-key-here
```

## Quick Start

### Programmatic Usage

```python
from pycad3d import load_part
from pycad3d.features import detect_features

# Load a STEP file
part = load_part("bracket.step")

# Get properties
print(f"Volume: {part.volume:.2f} mm3")
print(f"Surface Area: {part.area:.2f} mm2")
print(f"Faces: {part.num_faces}")

# Detect features
features = detect_features(part)
print(f"Holes: {len(features.holes)}")
print(f"Fillets: {len(features.fillets)}")

# Iterate over holes
for hole in features.holes:
    print(f"  {hole.feature_id}: D={hole.diameter:.2f}mm")
```

### Command Line Interface

```bash
# Show part information
pycad3d info bracket.step

# Detect features
pycad3d features bracket.step
pycad3d features bracket.step --type holes

# Measure distance between features
pycad3d distance bracket.step HOLE_1 HOLE_2

# Start interactive chat
pycad3d chat
```

### AI Agent Chat

```bash
# Start the chat interface
pycad3d-chat

# Or with a specific model
pycad3d-chat --model claude-sonnet-4-20250514
```

Example conversation:

```
[You] > Load bracket.step
[Assistant] I've loaded the part "bracket":
- Volume: 12,450.32 mm3
- Surface Area: 8,230.15 mm2
- 4 holes detected, 8 fillets

[You] > What is the diameter of the largest hole?
[Assistant] The largest hole is HOLE_2 with a diameter of 10.00 mm.

[You] > Measure the distance between HOLE_1 and HOLE_3
[Assistant] The center-to-center distance between HOLE_1 and HOLE_3 is 45.00 mm.
```

## Project Structure

```
PyCAD3D/
├── src/pycad3d/
│   ├── core/           # Core shape wrappers
│   ├── io/             # File I/O handlers
│   ├── analysis/       # Geometric analysis
│   ├── features/       # Feature detection
│   ├── agent/          # AI agent
│   └── cli/            # Command line interface
├── examples/           # Usage examples
└── tests/              # Unit tests
```

## Supported File Formats

| Format | Extension | Read | Write |
|--------|-----------|------|-------|
| STEP | .step, .stp | ✓ | ✓ |
| IGES | .iges, .igs | ✓ | ✓ |
| STL | .stl | ✓ | ✓ |

## Dependencies

- **pythonocc-core** >= 7.9.0 - OpenCASCADE bindings (via conda)
- **langchain** >= 0.3.0 - LLM framework
- **langchain-anthropic** >= 0.3.0 - Claude integration
- **langgraph** >= 0.2.0 - Agent framework
- **networkx** >= 3.0.0 - Graph algorithms
- **rich** >= 13.0.0 - CLI formatting
- **pydantic** >= 2.0.0 - Data validation

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run linting
ruff check src/

# Type checking
mypy src/pycad3d/
```

## License

MIT License

## Acknowledgments

- [pythonocc-core](https://github.com/tpaviot/pythonocc-core) - Python bindings for OpenCASCADE
- [OpenCASCADE](https://dev.opencascade.org/) - Open source CAD kernel
- [LangChain](https://langchain.com/) & [LangGraph](https://langchain-ai.github.io/langgraph/) - LLM frameworks
- [Anthropic Claude](https://www.anthropic.com/) - AI model
