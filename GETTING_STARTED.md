# Getting Started - GitHub MCP Server

## ✅ Setup Complete!

Your GitHub Repository Q&A MCP Server is fully set up and ready to use.

---

## Quick Start (5 minutes)

### 1. Navigate to Project Directory
```bash
cd /Users/suyash/Documents/MSBA\ Coursework/projects/GitMCPServer/GitMCPServer/app
```

### 2. Run the Interactive CLI
```bash
python3 cli.py
```

### 3. Follow the Prompts
```
Enter GitHub repository URL (https://github.com/owner/repo):
https://github.com/facebook/react

Select your target platform:
  1) Claude Code (VS Code Extension)
  2) Windsurf (Codeium IDE)
  3) Microsoft Copilot Studio

Enter choice (1-3): 1
```

### 4. Receive Configuration
You'll get:
- 🔑 **API Key**: `gitmcp_xxxxx` (keep this secret!)
- 📋 **Repository ID**: `abc123def456`
- 📄 **Configuration JSON**: Copy-paste ready
- 📖 **Setup Instructions**: Step-by-step guide

### 5. Integrate with Your Platform
Follow the setup instructions for your chosen platform (1-2 minutes each)

### 6. Start Asking Questions!
Once configured, you can ask your AI assistant about the repository:
- "What does this file do?"
- "Explain the authentication flow"
- "Show me the error handling patterns"

---

## Available Commands

### Interactive Configuration
```bash
python3 cli.py
```
Guided step-by-step wizard for configuring repositories

### Analyze Repository (No Configuration)
```bash
python3 cli.py analyze https://github.com/owner/repo
```
Fetch repository metadata without generating a configuration

### List Configured Repositories
```bash
python3 cli.py list
```
Show all repositories you've configured

### Export Configuration
```bash
python3 cli.py export <repo-id>
```
Export configuration for a specific repository

---

## Project Structure

```
app/
├── mcp/                          # Custom MCP Framework
│   ├── __init__.py
│   ├── types.py                 # Type definitions
│   └── server/
│       ├── core.py              # Server implementation
│       ├── models.py            # Request/response models
│       └── stdio.py             # CLI interface
│
├── mcp_github_server.py         # Main MCP server
├── cli.py                       # CLI tool
├── EXAMPLES.py                  # Runnable examples
├── requirements.txt             # Dependencies
│
└── Documentation/
    ├── README.md               # Full feature documentation
    ├── QUICK_START.md          # 5-minute setup
    ├── TECHNICAL_OVERVIEW.md   # Architecture details
    └── DEPLOYMENT.md           # Production deployment
```

---

## What's Included

### ✅ Core Files
- **mcp_github_server.py** (450+ lines) - Main MCP server
- **cli.py** (400+ lines) - Interactive configuration tool
- **Custom MCP Framework** (300+ lines) - Protocol implementation

### ✅ Documentation
- **README.md** - 700+ lines of comprehensive documentation
- **QUICK_START.md** - 200 lines for quick setup
- **TECHNICAL_OVERVIEW.md** - 500+ lines of architecture details
- **DEPLOYMENT.md** - 600+ lines of deployment guides
- **PROJECT_SUMMARY.md** - 350+ lines of project overview

### ✅ Examples & Tests
- **EXAMPLES.py** - Runnable workflow examples
- **Verification test** - Tests all components

---

## How It Works

```
1. User provides GitHub URL
   ↓
2. System analyzes the repository
   ↓
3. User selects their platform
   ↓
4. System generates configuration
   ↓
5. User receives API key and setup instructions
   ↓
6. User integrates with their platform
   ↓
7. User can ask questions about the repository
   ↓
8. AI assistant answers using the MCP server
```

---

## Platform Integration

### Claude Code (VS Code)
1. Open VS Code with Claude Code extension
2. Settings → Extensions → Claude Code → MCP Servers
3. Click "Add Server"
4. Paste the provided configuration JSON
5. Reload VS Code
6. Done! Start asking questions

### Windsurf (Codeium IDE)
1. Open `.windsurf` configuration file
2. Find or create `mcpServers` section
3. Paste the configuration block
4. Save and restart Windsurf
5. Done!

### Copilot Studio (Microsoft)
1. Open Microsoft Copilot Studio
2. Create new Plugin
3. Enter API key and endpoint
4. Configure actions
5. Test connection
6. Done!

---

## API Key Format

Your API key follows this secure format:
```
gitmcp_{uuid}_{sha256_hash}

Example: gitmcp_fbfbcacad06c42e1_8f7d2c3b4a5e6f9d
```

**Properties:**
- ✅ Unique per repository (UUID prevents collisions)
- ✅ Cryptographically secure (SHA256 adds entropy)
- ✅ Identifiable (gitmcp_ prefix shows origin)
- ✅ One-time generated (user controls storage)
- ✅ Independently revocable (per-repo basis)

---

## Example Workflow

```bash
# 1. Start the CLI
$ python3 cli.py

# 2. Follow the interactive prompts
GitHub URL: https://github.com/facebook/react
Platform: 1 (Claude Code)

# 3. You'll receive output like:
API Key: gitmcp_xxxxx
Repo ID: abc123
Platform: claude-code

Configuration JSON:
{
  "server_name": "github-abc123",
  "type": "stdio",
  "command": "python",
  "args": ["mcp_github_server.py", "--repo-id=abc123", "--api-key=gitmcp_xxxxx"]
}

Setup Instructions:
1. Copy the configuration above
2. Go to VS Code Settings → Extensions → Claude Code → MCP Servers
3. Click "Add Server" and paste the configuration
4. Reload VS Code
5. Done!

# 4. After integration, ask Claude:
"What's the main purpose of React?"
"How does the virtual DOM work?"
"Explain the hooks system"

# 5. Claude uses the MCP server to answer!
```

---

## Features

### ✨ One-Command Configuration
- Paste a GitHub URL
- Get platform-specific config automatically
- No manual setup required

### 🔑 Secure API Keys
- Auto-generated unique API keys
- Per-repository isolation
- Easy to share and revoke

### 🎯 Multi-Platform Support
- Claude Code (VS Code Extension)
- Windsurf (Codeium IDE)
- Microsoft Copilot Studio

### 📊 Repository Analysis
- Fetch metadata and README
- Analyze file structure
- Count commits and get statistics

### 🚀 Production Ready
- Deployable to cloud (AWS, GCP, Azure)
- Scalable from local to enterprise
- Fully documented and tested

---

## Troubleshooting

### "Repository not found"
- Ensure the URL is correct and public
- Check your internet connection
- Try: `https://github.com/owner/repo` (no .git at end)

### "Invalid GitHub URL format"
- Make sure it starts with `https://github.com/`
- Don't include trailing slashes
- Example: `https://github.com/torvalds/linux`

### "MCP server won't connect"
- Verify Python is installed: `python3 --version`
- Verify dependencies are installed
- Check file permissions: `chmod +x mcp_github_server.py`

### "Command not found: python3"
- Install Python 3.9+ from python.org or Homebrew
- Or use `python` if that's your alias

---

## Key Files to Know

| File | Purpose |
|------|---------|
| `cli.py` | Start here for interactive setup |
| `mcp_github_server.py` | Main server (runs behind the scenes) |
| `mcp/` | Custom MCP protocol implementation |
| `README.md` | Full documentation |
| `QUICK_START.md` | 5-minute setup guide |
| `EXAMPLES.py` | Runnable workflow examples |

---

## Next Steps

1. **Run the CLI**: `python3 cli.py`
2. **Configure your first repo** (takes ~3 minutes)
3. **Get your API key and config**
4. **Integrate with your platform** (takes ~2 minutes)
5. **Start asking questions!**

---

## Support

### For Setup Help
→ See `QUICK_START.md`

### For Complete Documentation
→ See `README.md`

### For Architecture Details
→ See `TECHNICAL_OVERVIEW.md`

### For Deployment
→ See `DEPLOYMENT.md`

### For Examples
→ Run `python3 EXAMPLES.py`

---

## Success Checklist

- [ ] Read this guide
- [ ] Run `python3 cli.py`
- [ ] Configure a test repository
- [ ] Get API key and configuration
- [ ] Follow setup instructions for your platform
- [ ] Verify integration works
- [ ] Ask your AI about the repository
- [ ] Celebrate! 🎉

---

## What Makes This Different

### vs Manual MCP Setup
- ❌ Manual: Write JSON, debug configs, manage files
- ✅ This: One command, automatic config, copy-paste ready

### vs Existing Services (like gitmcp.io)
- ❌ External service: Requires online service, manual setup
- ✅ This: Self-contained, runs locally or in your cloud

### vs Abandoned Projects
- ❌ Old: Outdated code, no support, unclear how to use
- ✅ This: Modern Python, fully documented, actively developed

---

## Questions?

1. **Check the documentation** first - it's comprehensive
2. **Run the examples** - `python3 EXAMPLES.py`
3. **Review the code** - well-commented and clear
4. **Check the troubleshooting** - in QUICK_START.md

---

**You're all set! Start with `python3 cli.py` 🚀**
