#!/usr/bin/env python3
"""
CLI Tool for GitHub Repository Q&A MCP Server Configuration
Provides an interactive interface to configure repositories
"""

import json
import sys
import argparse
from pathlib import Path
import subprocess
from mcp_github_server import (
    generate_config,
    fetch_github_repo_info,
    clone_and_analyze_repo,
    API_KEYS,
    REPO_CONFIGS
)


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^60}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.END}\n")


def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")


def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.END}")


def print_info(text):
    print(f"{Colors.CYAN}ℹ {text}{Colors.END}")


def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")


def validate_github_url(url: str) -> bool:
    """Validate GitHub URL format"""
    return url.startswith("https://github.com/") or url.startswith("http://github.com/")


def interactive_configure():
    """Interactive configuration wizard"""
    print_header("GitHub Repository Q&A Configuration")
    
    # Get repo URL
    while True:
        repo_url = input(f"{Colors.CYAN}Enter GitHub repository URL (https://github.com/owner/repo): {Colors.END}").strip()
        if not validate_github_url(repo_url):
            print_error("Invalid GitHub URL format")
            continue
        
        # Fetch and validate repo
        print_info("Validating repository...")
        repo_info = fetch_github_repo_info(repo_url)
        
        if "error" in repo_info:
            print_error(f"Repository error: {repo_info['error']}")
            continue
        
        print_success(f"Found repository: {repo_info['repo']}")
        print(f"  Description: {repo_info['description']}")
        print(f"  Language: {repo_info['language']}")
        print(f"  Stars: {repo_info['stars']}")
        break
    
    # Select platform
    print(f"\n{Colors.BOLD}Select your target platform:{Colors.END}")
    platforms = [
        ("1", "claude-code", "Claude Code (VS Code Extension)"),
        ("2", "windsurf", "Windsurf (Codeium IDE)"),
        ("3", "copilot-studio", "Microsoft Copilot Studio")
    ]
    
    for num, _, desc in platforms:
        print(f"  {num}) {desc}")
    
    while True:
        choice = input(f"{Colors.CYAN}Enter choice (1-3): {Colors.END}").strip()
        platform = next((p[1] for p in platforms if p[0] == choice), None)
        if platform:
            break
        print_error("Invalid choice")
    
    # Generate configuration
    print_info("Generating configuration...")
    config_result = generate_config(repo_url, platform)
    
    # Display results
    print_header("Configuration Complete!")
    
    print(f"{Colors.BOLD}Repository Details:{Colors.END}")
    print(f"  Name: {repo_info['repo']}")
    print(f"  URL: {repo_url}")
    print(f"  Owner: {repo_info['owner']}")
    print(f"  Language: {repo_info['language']}")
    print(f"  Stars: {repo_info['stars']}")
    
    print(f"\n{Colors.BOLD}Configuration Details:{Colors.END}")
    print(f"  Repo ID: {Colors.YELLOW}{config_result['repo_id']}{Colors.END}")
    print(f"  API Key: {Colors.YELLOW}{config_result['api_key']}{Colors.END}")
    print(f"  Platform: {platform}")
    
    print(f"\n{Colors.BOLD}Configuration:{Colors.END}")
    print(json.dumps(config_result['config'], indent=2))
    
    print(f"\n{Colors.BOLD}Setup Instructions:{Colors.END}")
    print(config_result['setup_instructions'])
    
    # Save to file
    config_file = Path(f"github-{config_result['repo_id']}-config.json")
    config_data = {
        "repo_url": repo_url,
        "repo_id": config_result['repo_id'],
        "api_key": config_result['api_key'],
        "platform": platform,
        "config": config_result['config'],
        "instructions": config_result['setup_instructions']
    }
    
    config_file.write_text(json.dumps(config_data, indent=2))
    print_success(f"Configuration saved to {config_file}")
    
    # Copy to clipboard option
    try:
        import pyperclip
        if input(f"\n{Colors.CYAN}Copy API key to clipboard? (y/n): {Colors.END}").lower() == 'y':
            pyperclip.copy(config_result['api_key'])
            print_success("API key copied to clipboard!")
    except ImportError:
        pass


def analyze_repo(repo_url: str):
    """Analyze a repository without configuration"""
    print_header(f"Analyzing Repository")
    
    if not validate_github_url(repo_url):
        print_error("Invalid GitHub URL format")
        return
    
    # Fetch repo info
    print_info("Fetching repository metadata...")
    repo_info = fetch_github_repo_info(repo_url)
    
    if "error" in repo_info:
        print_error(f"Error: {repo_info['error']}")
        return
    
    # Analyze structure
    print_info("Analyzing repository structure...")
    analysis = clone_and_analyze_repo(repo_url)
    
    # Display results
    print(f"\n{Colors.BOLD}Repository Information:{Colors.END}")
    print(f"  Name: {repo_info['repo']}")
    print(f"  Owner: {repo_info['owner']}")
    print(f"  URL: {repo_url}")
    print(f"  Description: {repo_info['description']}")
    print(f"  Language: {repo_info['language']}")
    print(f"  Stars: {repo_info['stars']}")
    print(f"  Topics: {', '.join(repo_info['topics']) if repo_info['topics'] else 'None'}")
    
    print(f"\n{Colors.BOLD}Repository Statistics:{Colors.END}")
    print(f"  Files: {analysis.get('file_count', 'Unknown')}")
    print(f"  Commits: {analysis.get('commits', 'Unknown')}")
    
    if 'sample_files' in analysis:
        print(f"\n{Colors.BOLD}Sample Files:{Colors.END}")
        for file in analysis['sample_files'][:10]:
            print(f"  • {file}")
    
    print(f"\n{Colors.BOLD}README (first 500 characters):{Colors.END}")
    print(repo_info['readme'][:500])
    if len(repo_info['readme']) > 500:
        print("...")


def list_configurations():
    """List all configured repositories"""
    print_header("Configured Repositories")
    
    if not REPO_CONFIGS:
        print_info("No repositories configured yet")
        return
    
    for repo_id, config in REPO_CONFIGS.items():
        print(f"\n{Colors.BOLD}Repository ID: {repo_id}{Colors.END}")
        print(f"  URL: {config['repo_url']}")
        print(f"  Platform: {config['platform']}")
        print(f"  Created: {config['created_at']}")
        print(f"  API Key: {config['api_key'][:20]}...")
        print(f"  Tools: {', '.join(config['tools_available'])}")


def export_config(repo_id: str, format: str = "json"):
    """Export configuration for a repository"""
    if repo_id not in REPO_CONFIGS:
        print_error(f"Repository not found: {repo_id}")
        return
    
    config = REPO_CONFIGS[repo_id]
    
    if format == "json":
        print(json.dumps(config, indent=2))
    elif format == "env":
        print(f"GITHUB_REPO_ID={repo_id}")
        print(f"GITHUB_API_KEY={config['api_key']}")
        print(f"GITHUB_REPO_URL={config['repo_url']}")
    elif format == "bash":
        print(f"#!/bin/bash")
        print(f"export GITHUB_REPO_ID={repo_id}")
        print(f"export GITHUB_API_KEY={config['api_key']}")
        print(f"export GITHUB_REPO_URL={config['repo_url']}")


def main():
    parser = argparse.ArgumentParser(
        description="GitHub Repository Q&A MCP Server Configuration Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive configuration
  python cli.py

  # Analyze a repository
  python cli.py analyze https://github.com/openai/gpt-4

  # List all configurations
  python cli.py list

  # Export configuration
  python cli.py export abc123 --format=json
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Configure command (default, no args)
    
    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze a repository")
    analyze_parser.add_argument("repo_url", help="GitHub repository URL")
    
    # List command
    subparsers.add_parser("list", help="List configured repositories")
    
    # Export command
    export_parser = subparsers.add_parser("export", help="Export configuration")
    export_parser.add_argument("repo_id", help="Repository ID")
    export_parser.add_argument("--format", choices=["json", "env", "bash"], 
                              default="json", help="Export format")
    
    # Start server command
    server_parser = subparsers.add_parser("server", help="Start the MCP server")
    server_parser.add_argument("--port", type=int, default=3000, help="Server port")
    
    args = parser.parse_args()
    
    if args.command == "analyze":
        analyze_repo(args.repo_url)
    elif args.command == "list":
        list_configurations()
    elif args.command == "export":
        export_config(args.repo_id, args.format)
    elif args.command == "server":
        print_info(f"Starting MCP server on port {args.port}...")
        print_warning("Run: python mcp-github-server.py")
    else:
        # Default: interactive configuration
        try:
            interactive_configure()
        except KeyboardInterrupt:
            print_warning("Configuration cancelled")
            sys.exit(0)


if __name__ == "__main__":
    main()
