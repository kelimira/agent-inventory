# Agent-Inventory

Create a multi-platform utility which scans the user's hard drive and takes inventory of:
1.  All the AI agent infrastructure installed, including location of installation and version.  This should include the ability to detect all the popular agentic frameworks and harnesses, including claude, antigravity, codex, openai etc.  We are trying to inventory all that is found.
2.  Metadata about usage of those agents:  when were they first used on that machine, when was the last usage, any interesting detail about how it is used.
3.  Does the agent have access to credentials to do its job?  I'm not sure if it's possible to accurately determine this, but I'm trying to determine what the agent has access to, and what it has accessed chronologically.

## Usage

    python3 -m aiinv                # human-readable report
    python3 -m aiinv --json         # machine-readable
    python3 -m aiinv --no-exec --root ~/code --depth 5

Pure standard library, Python 3.9+, macOS/Linux/Windows. Detects ~35 harnesses, IDEs, runtimes and
frameworks (Claude Code, Codex, Gemini CLI, Antigravity, Cursor, Aider, LangChain, OpenAI/Anthropic SDKs, ...)
via binaries, app bundles, global npm/pip packages, config dirs and project markers (CLAUDE.md, AGENTS.md, ...).

Credentials: reports credential file paths, permissions, timestamps, secret-like key *names* and which env var
*names* are set. Secret values are never read or printed. Credential timestamps come from filesystem metadata,
so "what it accessed chronologically" is approximated by activity/credential-file mtimes; OS keychain entries are not inspected.
