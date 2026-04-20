# Quick Start Guide - 5 Minutes to Q&A

## Installation (2 minutes)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Make script executable (optional)
chmod +x mcp-github-server.py cli.py
```

## Configuration (3 minutes)

```bash
# Run interactive configuration
python cli.py

# You'll be prompted for:
# 1. GitHub repository URL (paste: https://github.com/owner/repo)
# 2. Your target platform (choose 1, 2, or 3)
```

## What You Get

After running `python cli.py`, you'll receive:

1. **Repository ID**
   - Example: `abc123def456`
   - Unique identifier for your repo

2. **API Key**
   - Example: `gitmcp_a1b2c3d4e5f6_7g8h9i0j1k2l`
   - Keep this secret and safe

3. **Platform-Specific Configuration**
   - JSON configuration ready to paste
   - Platform: Claude Code, Windsurf, or Copilot Studio

4. **Setup Instructions**
   - Step-by-step guide for your platform
   - Copy-paste ready

## Platform Setup (varies by platform)

### Claude Code (VS Code) - 1 minute
1. Open VS Code with Claude Code extension
2. Settings → Extensions → Claude Code → MCP Servers
3. Click "Add MCP Server"
4. Paste the JSON configuration
5. Reload VS Code
6. Done! Ask Claude about your repo

### Windsurf (Codeium IDE) - 1 minute
1. Open `.windsurf` config file in your project
2. Find `mcpServers` section
3. Paste the configuration block
4. Save and restart Windsurf
5. Done!

### Copilot Studio (Microsoft) - 2 minutes
1. Open Copilot Studio
2. Create new Plugin
3. Fill in API key and endpoint
4. Create "Ask Repository" action
5. Test connection
6. Done!

## Start Asking Questions!

Once configured, you can ask your AI assistant:

- "What does the main.py file do?"
- "Explain the authentication flow"
- "Show me the error handling patterns"
- "What are the main classes in this project?"
- "How is the database structured?"
- "What dependencies does this project use?"

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Repository not found" | Check URL is public: `https://github.com/owner/repo` |
| "Invalid GitHub URL format" | Make sure it starts with `https://github.com/` |
| "MCP server won't connect" | Verify Python is installed: `python --version` |
| "Command not found: python" | Use `python3` or install Python 3.9+ |

## Next Steps

- See `README.md` for full documentation
- See `EXAMPLES.py` for workflow examples
- See `DEPLOYMENT.md` for cloud deployment
- See `TECHNICAL_OVERVIEW.md` for architecture details

## Support

1. **Check the docs** - README.md has comprehensive guides
2. **Run examples** - `python EXAMPLES.py` shows how it works
3. **Inspect the code** - Well-commented source code
4. **Review output** - Configuration includes helpful comments

## Files Included

- `mcp-github-server.py` - Main MCP server (runs the show)
- `cli.py` - Interactive configuration tool (start here!)
- `requirements.txt` - Python dependencies
- `README.md` - Full feature documentation
- `DEPLOYMENT.md` - Production deployment guides
- `EXAMPLES.py` - Runnable workflow examples
- `TECHNICAL_OVERVIEW.md` - Architecture and design

---

**You're all set! Run `python cli.py` and configure your first repository in minutes.** 🚀
