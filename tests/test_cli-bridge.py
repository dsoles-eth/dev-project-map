import sys
import pytest
import json
from unittest import mock
from pathlib import Path
from io import StringIO

# Assuming cli_bridge.py exists in the project root or PYTHONPATH
import cli_bridge


class TestCLI_Bridge:
    
    @pytest.fixture(autouse=True)
    def setup_env(self, monkeypatch):
        """Ensure imports are mocked consistently across tests."""
        monkeypatch.setattr('builtins.print', lambda *args: None)

    @pytest.fixture
    def mock_subprocess_run(self):
        return mock.patch.object(cli_bridge.subprocess, 'run')

    @pytest.fixture
    def mock_requests_get(self):
        return mock.patch.object(cli_bridge.requests, 'get')

    @pytest.fixture
    def mock_webbrowser_open(self):
        return mock.patch.object(cli_bridge.webbrowser, 'open')

    @pytest.fixture
    def mock_os_path_exists(self):
        return mock.patch.object(cli_bridge.os.path, 'exists')

    @pytest.fixture
    def mock_os_makedirs(self):
        return mock.patch.object(cli_bridge.os, 'makedirs')

    @pytest.fixture
    def temp_project_dir(self, tmp_path):
        return tmp_path / "test_project"

    @pytest.fixture
    def mock_stdout_capture(self):
        original_stdout = sys.stdout
        sys.stdout = StringIO()
        yield sys.stdout
        sys.stdout = original_stdout

    # --- Tests for trigger_scan ---

    @mock.patch.object(cli_bridge, 'os.path')
    @mock.patch.object(cli_bridge, 'subprocess')
    @mock.patch.object(cli_bridge, 'json')
    def test_trigger_scan_happy_path(self, mock_json, mock_subprocess, mock_os):
        """Test successful scan execution."""
        mock_os.path.exists.return_value = True
        mock_os.path.isdir.return_value = True
        mock_subprocess.run.return_value = mock.MagicMock(returncode=0, stdout=b'{ "status": "success" }')
        mock_json.loads.return_value = {'status': 'success'}

        result = cli_bridge.trigger_scan('/fake/path', output_dir='/fake/output')

        mock_subprocess.run.assert_called_once()
        assert result['status'] == 'success'
        assert 'output' in result

    @mock.patch.object(cli_bridge, 'os.path')
    def test_trigger_scan_invalid_path(self, mock_os):
        """Test error handling for non-existent scan path."""
        mock_os.path.exists.return_value = False

        with pytest.raises(FileNotFoundError):
            cli_bridge.trigger_scan('/non/existent/path', output_dir='/fake/output')
        
        mock_os.path.exists.assert_called_once_with('/non/existent/path')

    @mock.patch.object(cli_bridge, 'os.path')
    @mock.patch.object(cli_bridge, 'subprocess')
    def test_trigger_scan_execution_error(self, mock_subprocess, mock_os):
        """Test handling of scan execution failure."""
        mock_os.path.exists.return_value = True
        mock_os.path.isdir.return_value = True
        mock_subprocess.run.side_effect = subprocess.CalledProcessError(1, 'cmd', b'error')

        with pytest.raises(Exception):
            cli_bridge.trigger_scan('/fake/path', output_dir='/fake/output')

    # --- Tests for update_cache ---

    @mock.patch.object(cli_bridge, 'requests')
    def test_update_cache_success(self, mock_requests):
        """Test successful cache update via API."""
        mock_response = mock.MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'cached': True, 'version': 1}
        mock_requests.get.return_value = mock_response

        result = cli_bridge.update_cache('repo_alpha', 'https://api.example.com/repo_alpha')

        assert result is True
        mock_requests.get.assert_called_once()

    @mock.patch.object(cli_bridge, 'requests')
    def test_update_cache_http_error(self, mock_requests):
        """Test handling of HTTP 500 error."""
        mock_response = mock.MagicMock()
        mock_response.status_code = 500
        mock_response.raise_for_status.side_effect = cli_bridge.requests.exceptions.HTTPError('Server Error')
        mock_requests.get.return_value = mock_response

        with pytest.raises(cli_bridge.requests.exceptions.HTTPError):
            cli_bridge.update_cache('repo_alpha', 'https://api.example.com/repo_alpha')

    @mock.patch.object(cli_bridge, 'requests')
    def test_update_cache_network_fail(self, mock_requests):
        """Test handling of connection timeout."""
        mock_requests.get.side_effect = cli_bridge.requests.exceptions.ConnectionError

        with pytest.raises(cli_bridge.requests.exceptions.ConnectionError):
            cli_bridge.update_cache('repo_alpha', 'https://api.example.com/repo_alpha')

    # --- Tests for launch_dashboard ---

    @mock.patch.object(cli_bridge, 'webbrowser')
    def test_launch_dashboard_open_browser(self, mock_webbrowser, mock_os):
        """Test dashboard launches browser."""
        mock_os.path.exists.return_value = True
        cli_bridge.launch_dashboard(8080)

        mock_webbrowser.open.assert_called_once()

    @mock.patch.object(cli_bridge, 'subprocess')
    def test_launch_dashboard_start_server(self, mock_subprocess):
        """Test dashboard process startup."""
        mock_subprocess.run.return_value = mock.MagicMock(returncode=0)
        cli_bridge.launch_dashboard(9000)

        mock_subprocess.run.assert_called_once()

    @mock.patch.object(cli_bridge, 'os.path')
    def test_launch_dashboard_invalid_port(self, mock_os):
        """Test rejection of invalid port range."""
        mock_os.path.exists.return_value = True

        with pytest.raises(ValueError):
            cli_bridge.launch_dashboard(99999)

    # --- Tests for main ---

    @mock.patch.object(sys, 'argv')
    def test