import pytest
from unittest.mock import patch, MagicMock, call
from flask import Flask, json
from web_server import app, get_code_map, search_codebase, render_dashboard, health_check
from werkzeug.test import Client

# Fixtures
@pytest.fixture
def mock_config():
    """Fixture to provide mock configuration."""
    return MagicMock()

@pytest.fixture
def client():
    """Create a test client for the Flask app."""
    with app.test_client() as client:
        yield client

@pytest.fixture
def mock_database():
    """Mock external database or API dependency."""
    with patch('web_server.get_codebase_data') as mock_get:
        mock_get.return_value = {
            'file_structure': ['src', 'tests', 'docs'],
            'lines_of_code': 1500
        }
        yield mock_get

# Tests for get_code_map
class TestGetCodeMap:
    @patch('web_server.load_config')
    def test_get_code_map_happy_path(self, mock_load, mock_database):
        mock_load.return_value = {'project_root': '/tmp/project'}
        result = get_code_map()
        assert 'file_structure' in result
        assert result['file_structure'] == ['src', 'tests', 'docs']
        mock_load.assert_called_once()

    @patch('web_server.load_config')
    def test_get_code_map_empty_structure(self, mock_load, mock_database):
        mock_load.return_value = {'project_root': '/tmp/empty'}
        mock_database.return_value = {'file_structure': [], 'lines_of_code': 0}
        result = get_code_map()
        assert 'file_structure' in result
        assert len(result['file_structure']) == 0

    @patch('web_server.load_config')
    def test_get_code_map_error_handling(self, mock_load, mock_database):
        mock_load.side_effect = FileNotFoundError("Config not found")
        with pytest.raises(FileNotFoundError):
            get_code_map()

# Tests for search_codebase
class TestSearchCodebase:
    @patch('web_server.get_codebase_data')
    @patch('web_server.config')
    def test_search_codebase_happy_path(self, mock_config, mock_get):
        mock_config.SEARCHABLE_DIRS = ['src', 'tests']
        mock_get.return_value = {
            'files': {'src/main.py': ['def hello():', '    pass']}
        }
        results = search_codebase("def hello")
        assert len(results) > 0
        assert 'src/main.py' in results[0]

    @patch('web_server.get_codebase_data')
    @patch('web_server.config')
    def test_search_codebase_no_results(self, mock_config, mock_get):
        mock_config.SEARCHABLE_DIRS = ['src']
        mock_get.return_value = {'files': {'src/main.py': ['pass']}}
        results = search_codebase("undefined_function_xyz")
        assert len(results) == 0

    @patch('web_server.get_codebase_data')
    @patch('web_server.config')
    def test_search_codebase_empty_query(self, mock_config, mock_get):
        mock_config.SEARCHABLE_DIRS = ['src']
        mock_get.return_value = {'files': {}}
        results = search_codebase("")
        assert isinstance(results, list)
        mock_get.assert_called_once()

# Tests for render_dashboard
class TestRenderDashboard:
    @patch('web_server.app')
    @patch('web_server.jinja_env')
    def test_render_dashboard_happy_path(self, mock_env, mock_app):
        mock_template = MagicMock()
        mock_template.render.return_value = "<html>Dashboard</html>"
        mock_env.get_template.return_value = mock_template
        
        result = render_dashboard({'status': 'active'})
        assert result == "<html>Dashboard</html>"
        mock_env.get_template.assert_called_with('dashboard.html')

    @patch('web_server.app')
    @patch('web_server.jinja_env')
    def test_render_dashboard_exception_handling(self, mock_env, mock_app):
        mock_env.get_template.side_effect = FileNotFoundError("Template missing")
        with pytest.raises(FileNotFoundError):
            render_dashboard({'status': 'active'})

    @patch('web_server.app')
    @patch('web_server.jinja_env')
    def test_render_dashboard_context_passing(self, mock_env, mock_app):
        mock_template = MagicMock()
        mock_template.render.return_value = ""
        mock_env.get_template.return_value = mock_template
        
        data = {'files': ['test.py'], 'count': 10}
        render_dashboard(data)
        mock_template.render.assert_called_once_with(data)

# Tests for health_check
class TestHealthCheck:
    @patch('web_server.db')
    def test_health_check_successful(self, mock_db):
        mock_db.ping.return_value = True
        status = health_check()
        assert status == 'healthy'

    @patch('web_server.db')
    def test_health_check_failure(self, mock_db):
        mock_db.ping.side_effect = Exception("Connection lost")
        status = health_check()
        assert status == 'unhealthy'