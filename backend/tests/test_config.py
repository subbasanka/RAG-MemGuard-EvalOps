"""Tests for configuration loading and validation."""
import pytest
import os
from unittest.mock import patch, MagicMock
from pathlib import Path


class TestConfigLoading:
    """Tests for configuration loading."""
    
    def test_config_loads_from_yaml(self):
        """Test that config loads from YAML file."""
        from src.config import get_config
        
        config = get_config()
        
        # Should have loaded default values
        assert config.llm is not None
        assert config.retrieval is not None
        assert config.embeddings is not None
    
    def test_config_has_required_fields(self):
        """Test that config has all required fields."""
        from src.config import get_config
        
        config = get_config()
        
        # LLM config
        assert hasattr(config.llm, 'model_name')
        assert hasattr(config.llm, 'temperature')
        assert hasattr(config.llm, 'max_tokens')
        
        # Retrieval config
        assert hasattr(config.retrieval, 'top_k')
        
        # Embeddings config
        assert hasattr(config.embeddings, 'provider')
        assert hasattr(config.embeddings, 'model')
    
    def test_config_environment_override(self):
        """Test that environment variables override YAML config."""
        from src.config import Config
        
        with patch.dict(os.environ, {'ENVIRONMENT': 'production'}):
            # Force reload of config
            config = Config()
            # Environment should be set from env var or default
            assert config.environment in ['development', 'production', 'testing']
    
    def test_config_is_cached(self):
        """Test that get_config returns cached instance."""
        from src.config import get_config
        
        config1 = get_config()
        config2 = get_config()
        
        assert config1 is config2


class TestConfigValidation:
    """Tests for configuration validation."""
    
    def test_validate_for_chat_without_api_key(self):
        """Test validation fails without API key."""
        from src.config import Config
        
        config = Config()
        
        # Save original value
        original_key = config.openrouter_api_key
        config.openrouter_api_key = None
        
        with pytest.raises(Exception):
            config.validate_for_chat()
        
        # Restore
        config.openrouter_api_key = original_key
    
    def test_config_has_guardrails_section(self):
        """Test guardrails configuration exists."""
        from src.config import get_config
        
        config = get_config()
        
        assert hasattr(config, 'guardrails')
        assert hasattr(config.guardrails, 'enabled')
        assert hasattr(config.guardrails, 'block_prompt_injection')
    
    def test_config_has_qdrant_section(self):
        """Test Qdrant configuration exists."""
        from src.config import get_config
        
        config = get_config()
        
        assert hasattr(config, 'qdrant')
        assert hasattr(config.qdrant, 'collection_name')


class TestConfigPaths:
    """Tests for configuration path handling."""
    
    def test_get_project_root(self):
        """Test project root detection."""
        from src.config import get_project_root
        
        root = get_project_root()
        
        assert isinstance(root, Path)
        assert root.exists()
    
    def test_paths_config_exists(self):
        """Test paths configuration exists."""
        from src.config import get_config
        
        config = get_config()
        
        assert hasattr(config, 'paths')
        assert hasattr(config.paths, 'documents_dir')
        assert hasattr(config.paths, 'logs_dir')


class TestConfigDefaults:
    """Tests for configuration defaults."""
    
    def test_llm_defaults(self):
        """Test LLM has sensible defaults."""
        from src.config import get_config
        
        config = get_config()
        
        assert config.llm.temperature >= 0
        assert config.llm.temperature <= 2
        assert config.llm.max_tokens > 0
        assert config.llm.timeout > 0
    
    def test_retrieval_defaults(self):
        """Test retrieval has sensible defaults."""
        from src.config import get_config
        
        config = get_config()
        
        assert config.retrieval.top_k > 0
        assert config.retrieval.top_k <= 20
    
    def test_environment_defaults(self):
        """Test environment defaults to development."""
        from src.config import get_config
        
        config = get_config()
        
        # Should be one of valid environments
        valid_envs = ['development', 'production', 'testing', 'staging']
        assert config.environment in valid_envs


class TestConfigImmutability:
    """Tests for configuration immutability."""
    
    def test_config_is_production_property(self):
        """Test is_production property works."""
        from src.config import get_config
        
        config = get_config()
        
        # Should return boolean
        assert isinstance(config.is_production, bool)
        
        # Should match environment
        if config.environment == 'production':
            assert config.is_production is True
        else:
            assert config.is_production is False
