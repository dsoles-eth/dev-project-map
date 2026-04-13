# DevProjectMap: Interactive Codebase Visualizer

![Python Version](https://img.shields.io/badge/Python-3.8%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Stars](https://img.shields.io/github/stars/dev-project-map/dev-project-map?style=social)

A local, privacy-first web-based dashboard that visualizes your codebase structure, imports, and dependencies for easier navigation and onboarding. DevProjectMap empowers Software Engineers and Tech Leads to understand complex architectures at a glance without relying on external cloud services.

## Features

- **Codebase Visualization**: Automatically scans repositories to detect language types and generate an interactive directory structure.
- **Dependency Graphs**: Uses `networkx` to extract import statements and render directed graphs showing relationships between modules.
- **Full-Text Search**: Built-in indexer for rapid searching of file contents and comments within the local environment.
- **Privacy Focused**: All analysis runs locally; no code is uploaded to external servers.
- **Exportable Reports**: Export the generated code map as static HTML or JSON for documentation and team sharing.
- **Lightweight & Fast**: Built with `FastAPI` and `Jinja2` for a snappy web