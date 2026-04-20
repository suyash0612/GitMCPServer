#!/usr/bin/env python3
"""
Quick Start Example: GitHub Repository Q&A MCP Server

This example demonstrates:
1. Analyzing a GitHub repository
2. Configuring it for different platforms
3. Generating API keys and configurations
"""

import json
import sys

# In a real setup, you'd import from the installed module
# from github_repo_qa_mcp import (
#     generate_config,
#     fetch_github_repo_info,
#     clone_and_analyze_repo
# )

# For this example, we'll show the workflow

def example_1_analyze_repository():
    """Example 1: Analyze a GitHub repository"""
    print("=" * 70)
    print("EXAMPLE 1: Analyze a GitHub Repository")
    print("=" * 70)
    
    repo_url = "https://github.com/openai/gpt-4"
    
    print(f"\n📦 Analyzing repository: {repo_url}")
    print("\nThis would fetch:")
    print("  ✓ Repository metadata (description, stars, language)")
    print("  ✓ README content")
    print("  ✓ File structure and statistics")
    print("  ✓ Commit history")
    
    # In real execution:
    # repo_info = fetch_github_repo_info(repo_url)
    # analysis = clone_and_analyze_repo(repo_url)
    
    example_output = {
        "owner": "openai",
        "repo": "gpt-4",
        "description": "GPT-4 related resources",
        "stars": 15420,
        "language": "Python",
        "topics": ["gpt", "ai", "openai"],
        "file_count": 47,
        "sample_files": [
            "README.md",
            "gpt4_guide.md",
            "examples/basic_usage.py",
            "examples/advanced_features.py"
        ],
        "commits": "342"
    }
    
    print("\n📊 Analysis Results:")
    print(json.dumps(example_output, indent=2))


def example_2_configure_for_claude_code():
    """Example 2: Configure repository for Claude Code"""
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Configure for Claude Code (VS Code Extension)")
    print("=" * 70)
    
    repo_url = "https://github.com/anthropic-ai/anthropic-sdk-python"
    
    print(f"\n🔧 Configuring: {repo_url}")
    
    # In real execution:
    # config = generate_config(repo_url, platform="claude-code")
    
    example_config = {
        "success": True,
        "repo_id": "abc123def456",
        "api_key": "gitmcp_a1b2c3d4e5f6_7g8h9i0j1k2l",
        "platform": "claude-code",
        "config": {
            "server_name": "github-abc123def456",
            "type": "stdio",
            "command": "python",
            "args": [
                "mcp-github-server.py",
                "--repo-id=abc123def456",
                "--api-key=gitmcp_a1b2c3d4e5f6_7g8h9i0j1k2l"
            ],
            "env": {
                "GITHUB_REPO_ID": "abc123def456",
                "GITHUB_API_KEY": "gitmcp_a1b2c3d4e5f6_7g8h9i0j1k2l"
            }
        }
    }
    
    print("\n✅ Configuration Generated!")
    print(f"📋 Repo ID: {example_config['repo_id']}")
    print(f"🔑 API Key: {example_config['api_key']}")
    
    print("\n📋 Configuration to use in VS Code:")
    print(json.dumps(example_config['config'], indent=2))
    
    print("\n📖 Setup Instructions:")
    print("""
1. Open VS Code with Claude Code extension
2. Go to Settings → Extensions → Claude Code → MCP Servers
3. Click "Add MCP Server"
4. Paste the configuration JSON above
5. Click Save and Reload
6. In Claude Code, you can now ask:
   - "What does client.py do?"
   - "Explain the authentication flow"
   - "Show me the main API classes"
""")


def example_3_configure_for_windsurf():
    """Example 3: Configure repository for Windsurf"""
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Configure for Windsurf (Codeium IDE)")
    print("=" * 70)
    
    repo_url = "https://github.com/facebook/react"
    
    print(f"\n🔧 Configuring: {repo_url}")
    
    # In real execution:
    # config = generate_config(repo_url, platform="windsurf")
    
    example_config = {
        "success": True,
        "repo_id": "xyz789abc123",
        "api_key": "gitmcp_x9y8z7w6v5u4_t3s2r1q0p9o8n",
        "platform": "windsurf",
        "config": {
            "mcpServers": {
                "github-xyz789abc123": {
                    "command": "python",
                    "args": [
                        "mcp-github-server.py",
                        "--repo-id=xyz789abc123",
                        "--api-key=gitmcp_x9y8z7w6v5u4_t3s2r1q0p9o8n"
                    ]
                }
            }
        }
    }
    
    print("\n✅ Configuration Generated!")
    print(f"📋 Repo ID: {example_config['repo_id']}")
    print(f"🔑 API Key: {example_config['api_key']}")
    
    print("\n📋 Add to your .windsurf config:")
    print(json.dumps(example_config['config'], indent=2))
    
    print("\n📖 Setup Instructions:")
    print("""
1. Open your .windsurf configuration file
2. Locate the mcpServers section
3. Add the configuration above
4. Save and restart Windsurf
5. In Windsurf, you can now query the React repository
6. Example queries:
   - "How does React's fiber architecture work?"
   - "Explain the hooks implementation"
   - "What are the performance optimizations?"
""")


def example_4_configure_for_copilot_studio():
    """Example 4: Configure repository for Microsoft Copilot Studio"""
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Configure for Microsoft Copilot Studio")
    print("=" * 70)
    
    repo_url = "https://github.com/microsoft/vscode"
    
    print(f"\n🔧 Configuring: {repo_url}")
    
    # In real execution:
    # config = generate_config(repo_url, platform="copilot-studio")
    
    example_config = {
        "success": True,
        "repo_id": "mno456pqr789",
        "api_key": "gitmcp_m1n2o3p4q5r6_s7t8u9v0w1x2",
        "platform": "copilot-studio",
        "config": {
            "name": "GitHub Repo: mno456pqr789",
            "description": "Question answering server for GitHub repository",
            "config": {
                "api_key": "gitmcp_m1n2o3p4q5r6_s7t8u9v0w1x2",
                "repo_id": "mno456pqr789",
                "endpoint": "http://localhost:3000/mcp?repo_id=mno456pqr789&api_key=gitmcp_m1n2o3p4q5r6_s7t8u9v0w1x2"
            }
        }
    }
    
    print("\n✅ Configuration Generated!")
    print(f"📋 Repo ID: {example_config['repo_id']}")
    print(f"🔑 API Key: {example_config['api_key']}")
    
    print("\n📋 Configuration for Copilot Studio:")
    print(json.dumps(example_config['config'], indent=2))
    
    print("\n📖 Setup Instructions:")
    print("""
1. Open Microsoft Copilot Studio
2. Create a new Plugin
3. Fill in the configuration details:
   - Name: GitHub Repo: mno456pqr789
   - API Key: gitmcp_m1n2o3p4q5r6_s7t8u9v0w1x2
   - Endpoint: http://localhost:3000/mcp
4. Add an Action called "Ask Repository Question"
5. Test the connection
6. Now you can add this to your Copilot
7. Users can ask questions about your VS Code repository!
""")


def example_5_workflow():
    """Example 5: Complete workflow"""
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Complete Workflow - From URL to Q&A")
    print("=" * 70)
    
    print("""
STEP 1: User provides GitHub URL
   Input: https://github.com/anthropic-ai/anthropic-sdk-python

STEP 2: System analyzes the repository
   ✓ Fetch metadata from GitHub API
   ✓ Clone and analyze structure
   ✓ Extract README and key files

STEP 3: User selects their platform
   Options:
   1. Claude Code (VS Code)
   2. Windsurf (Codeium)
   3. Microsoft Copilot Studio

STEP 4: System generates configuration
   ✓ Create unique API key: gitmcp_<uuid>_<hash>
   ✓ Generate repo ID: <md5_hash>
   ✓ Format config for selected platform

STEP 5: User receives configuration
   Output includes:
   ✓ API Key (secure, unique)
   ✓ Platform-specific config JSON
   ✓ Step-by-step setup instructions
   ✓ Verification commands

STEP 6: User sets up MCP server
   ✓ Paste config into their platform
   ✓ Restart the application
   ✓ Verify connection works

STEP 7: User can now ask questions
   Examples:
   - "What's the main entry point of this library?"
   - "How does authentication work?"
   - "Show me the error handling patterns"
   - "What are the main classes?"

STEP 8: System answers using the repository
   ✓ Searches relevant files
   ✓ Extracts context
   ✓ Generates answer using Claude
   ✓ Returns formatted response
""")


def example_6_api_endpoints():
    """Example 6: REST API Endpoints (for cloud deployment)"""
    print("\n" + "=" * 70)
    print("EXAMPLE 6: REST API Endpoints (Cloud Deployment)")
    print("=" * 70)
    
    print("""
POST /configure
  Request:
  {
    "repo_url": "https://github.com/owner/repo",
    "platform": "claude-code"
  }
  
  Response:
  {
    "success": true,
    "repo_id": "abc123def456",
    "api_key": "gitmcp_...",
    "config": { ... },
    "setup_instructions": "..."
  }

POST /analyze
  Request:
  {
    "repo_url": "https://github.com/owner/repo"
  }
  
  Response:
  {
    "owner": "owner",
    "repo": "repo",
    "description": "...",
    "stars": 1234,
    "language": "Python",
    "readme": "..."
  }

POST /ask
  Request:
  {
    "repo_id": "abc123def456",
    "api_key": "gitmcp_...",
    "question": "What does this repo do?"
  }
  
  Response:
  {
    "answer": "...",
    "context": {...},
    "relevant_files": [...]
  }

GET /health
  Response: { "status": "healthy" }
""")


def example_7_security():
    """Example 7: Security Features"""
    print("\n" + "=" * 70)
    print("EXAMPLE 7: Security Features")
    print("=" * 70)
    
    print("""
🔒 API Key Security:
  ✓ Unique per repository
  ✓ Generated with cryptographic randomness
  ✓ Format: gitmcp_<UUID>_<SHA256>
  ✓ Can be revoked independently
  ✓ Never transmitted in logs

🔐 Repository Isolation:
  ✓ Each repo has its own config
  ✓ API keys cannot be used for other repos
  ✓ Separate storage for each configuration

🛡️ Input Validation:
  ✓ GitHub URL format validation
  ✓ Repository existence verification
  ✓ Sanitization of user inputs

🚨 Rate Limiting:
  ✓ Limit requests per API key
  ✓ Prevent brute force attacks
  ✓ DDoS protection

📊 Audit Logging:
  ✓ Log all configuration requests
  ✓ Track API key usage
  ✓ Monitor repository access

💾 Secure Storage:
  ✓ Hash API keys before storing
  ✓ Use environment variables for secrets
  ✓ Encrypted database connections
""")


def main():
    """Run all examples"""
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "GitHub Repository Q&A MCP Server - Quick Start Examples".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "=" * 68 + "╝")
    
    examples = [
        ("1", "Analyze a Repository", example_1_analyze_repository),
        ("2", "Configure for Claude Code", example_2_configure_for_claude_code),
        ("3", "Configure for Windsurf", example_3_configure_for_windsurf),
        ("4", "Configure for Copilot Studio", example_4_configure_for_copilot_studio),
        ("5", "Complete Workflow", example_5_workflow),
        ("6", "REST API Endpoints", example_6_api_endpoints),
        ("7", "Security Features", example_7_security),
    ]
    
    # Run all examples
    for num, title, func in examples:
        try:
            func()
        except Exception as e:
            print(f"\n❌ Error in Example {num}: {e}")
    
    print("\n" + "=" * 70)
    print("✅ Examples Complete!")
    print("=" * 70)
    print("""
Next Steps:
1. Read the README.md for detailed documentation
2. Install dependencies: pip install -r requirements.txt
3. Run the CLI: python cli.py
4. Choose your platform and GitHub repository
5. Follow the setup instructions
6. Start asking questions about your code!

For deployment to production, see DEPLOYMENT.md
""")


if __name__ == "__main__":
    main()
