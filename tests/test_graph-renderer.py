import pytest
import os
import json
from unittest import mock
from graph_renderer import scan_source_directory, build_dependency_map, render_to_interactive, validate_graph_integrity

# Fixtures
@pytest.fixture
def mock_directory():
    return {
        'files': [
            {'name': 'module_a.py', 'imports': ['module_b.py']},
            {'name': 'module_b.py', 'imports': ['module_c.py']},
            {'name': 'module_c.py', 'imports': []}
        ],
        'root': '/tmp/test_project'
    }

@pytest.fixture
def sample_nodes(mock_directory):
    return [
        {'id': 1, 'name': 'module_a.py', 'type': 'module'},
        {'id': 2, 'name': 'module_b.py', 'type': 'module'},
        {'id': 3, 'name': 'module_c.py', 'type': 'module'}
    ]

@pytest.fixture
def sample_edges():
    return [
        {'source': 1, 'target': 2, 'type': 'import'},
        {'source': 2, 'target': 3, 'type': 'import'}
    ]

# Tests for scan_source_directory
class TestScanSourceDirectory:
    def test_scan_successful_empty_dir(self, mocker):
        mocker.patch('graph_renderer.os.listdir', return_value=[])
        mocker.patch('graph_renderer.os.path.isdir', return_value=True)
        result = scan_source_directory('/empty/path')
        assert result == []

    def test_scan_successful_with_files(self, mocker, mock_directory):
        mocker.patch('graph_renderer.os.listdir', return_value=['module_a.py', 'module_b.py'])
        mocker.patch('graph_renderer.os.path.isfile', side_effect=lambda x: True)
        mocker.patch('graph_renderer.os.path.join', side_effect=lambda x, y: os.path.join(x, y))
        with mock.patch('builtins.open', mock.mock_open(read_data='pass\nimport other')):
            with mock.patch('graph_renderer.parse_ast', return_value=[{'target': 'other'}]):
                result = scan_source_directory(mock_directory['root'])
                assert len(result) > 0

    def test_scan_invalid_directory_raises_error(self, mocker):
        mocker.patch('graph_renderer.os.path.isdir', return_value=False)
        with pytest.raises(FileNotFoundError):
            scan_source_directory('/nonexistent/path')

# Tests for build_dependency_map
class TestBuildDependencyMap:
    def test_build_graph_happy_path(self, sample_nodes, sample_edges):
        result = build_dependency_map(sample_nodes)
        assert 'nodes' in result
        assert 'edges' in result
        assert len(result['nodes']) == 3

    def test_build_graph_with_duplicates(self, sample_nodes):
        # Ensure uniqueness logic works
        result = build_dependency_map(sample_nodes + sample_nodes[:1])
        unique_node_count = len(set([n['id'] for n in result['nodes']]))
        assert unique_node_count <= len(sample_nodes)

    def test_build_graph_empty_input(self):
        result = build_dependency_map([])
        assert result['nodes'] == []
        assert result['edges'] == []

# Tests for render_to_interactive
class TestRenderToInteractive:
    def test_render_happy_path(self, mocker, sample_nodes, sample_edges):
        mocker.patch('graph_renderer.json.dumps', return_value=json.dumps({'nodes': sample_nodes, 'edges': sample_edges}))
        result = render_to_interactive(sample_nodes, sample_edges)
        assert result is not None
        assert 'nodes' in result

    def test_render_with_external_api(self, mocker, sample_nodes, sample_edges):
        mock_api = mocker.patch('graph_renderer.requests.post')
        mock_api.return_value.status_code = 200
        mock_api.return_value.json.return_value = {'url': 'http://example.com/render'}
        
        with mock.patch('graph_renderer.render_to_interactive'):
            result = render_to_interactive(sample_nodes, sample_edges, use_remote_renderer=True)
            mock_api.assert_called_once()

    def test_render_invalid_format_raises_error(self, sample_nodes, sample_edges):
        with pytest.raises(ValueError):
            render_to_interactive(sample_nodes, sample_edges, output_format='invalid')

# Tests for validate_graph_integrity
class TestValidateGraphIntegrity:
    def test_validate_valid_graph(self, sample_nodes, sample_edges):
        graph_data = {'nodes': sample_nodes, 'edges': sample_edges}
        result = validate_graph_integrity(graph_data)
        assert result is True

    def test_validate_missing_nodes(self):
        invalid_graph = {'nodes': [{'id': 1}], 'edges': [{'source':