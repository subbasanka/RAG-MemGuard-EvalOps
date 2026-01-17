import sys
import os
from pathlib import Path
from unittest.mock import MagicMock
from types import ModuleType

# Create mock modules that behave like packages with submodules
def create_mock_module(name):
    """Create a mock module that supports attribute access and submodules."""
    mock = MagicMock()
    mock.__name__ = name
    mock.__file__ = f"<mock {name}>"
    mock.__loader__ = None
    mock.__spec__ = None
    return mock

# Mock qdrant_client package and its submodules
qdrant_mock = create_mock_module("qdrant_client")
qdrant_models_mock = create_mock_module("qdrant_client.models")
qdrant_mock.models = qdrant_models_mock

# Mock common classes used
qdrant_models_mock.Distance = MagicMock()
qdrant_models_mock.VectorParams = MagicMock()
qdrant_models_mock.SparseVectorParams = MagicMock()
qdrant_models_mock.SparseIndexParams = MagicMock()
qdrant_models_mock.PayloadSchemaType = MagicMock()

sys.modules["qdrant_client"] = qdrant_mock
sys.modules["qdrant_client.models"] = qdrant_models_mock

# Mock fastembed
fastembed_mock = create_mock_module("fastembed")
sys.modules["fastembed"] = fastembed_mock

# Mock langchain_qdrant
langchain_qdrant_mock = create_mock_module("langchain_qdrant")
sys.modules["langchain_qdrant"] = langchain_qdrant_mock

# Add the project root (backend directory) to sys.path
# This allows 'src' to be imported in tests
root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))
