"""Catalog of known agent harnesses and frameworks.

Paths are relative to the user's home directory. Credential entries list
file locations and environment variable names only; secret values are never read.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Spec:
    name: str
    kind: str  # harness | ide | framework | runtime
    dirs: tuple = ()  # state/config directories
    bins: tuple = ()  # executables on PATH
    apps: tuple = ()  # application bundles / install dirs
    pip: tuple = ()  # Python distributions
    npm: tuple = ()  # global npm packages
    usage: tuple = ()  # dirs/files whose timestamps reflect usage
    cred_files: tuple = ()
    env: tuple = ()
    mcp_files: tuple = ()  # JSON files with an "mcpServers" map


CATALOG = (
    Spec("Claude Code", "harness", dirs=(".claude",), bins=("claude",),
         npm=("@anthropic-ai/claude-code",),
         usage=(".claude/projects", ".claude/history.jsonl", ".claude/todos"),
         cred_files=(".claude/.credentials.json", ".claude.json"),
         env=("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN"),
         mcp_files=(".claude.json", ".claude/settings.json")),
    Spec("Claude Desktop", "harness",
         dirs=("Library/Application Support/Claude", ".config/Claude", "AppData/Roaming/Claude"),
         apps=("/Applications/Claude.app",),
         usage=("Library/Application Support/Claude", ".config/Claude", "AppData/Roaming/Claude"),
         mcp_files=("Library/Application Support/Claude/claude_desktop_config.json",
                    ".config/Claude/claude_desktop_config.json",
                    "AppData/Roaming/Claude/claude_desktop_config.json")),
    Spec("OpenAI Codex CLI", "harness", dirs=(".codex",), bins=("codex",),
         npm=("@openai/codex",), usage=(".codex/sessions", ".codex/history.jsonl"),
         cred_files=(".codex/auth.json",), env=("OPENAI_API_KEY", "CODEX_API_KEY"),
         mcp_files=()),
    Spec("Gemini CLI", "harness", dirs=(".gemini",), bins=("gemini",),
         npm=("@google/gemini-cli",), usage=(".gemini/tmp", ".gemini/history"),
         cred_files=(".gemini/oauth_creds.json", ".gemini/.env"),
         env=("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"),
         mcp_files=(".gemini/settings.json",)),
    Spec("Google Antigravity", "ide", dirs=(".antigravity", ".gemini/antigravity",
         "Library/Application Support/Antigravity", ".config/Antigravity"),
         bins=("antigravity", "agy"), apps=("/Applications/Antigravity.app",),
         usage=(".gemini/antigravity", ".antigravity", "Library/Application Support/Antigravity",
                ".config/Antigravity"),
         mcp_files=(".gemini/antigravity/mcp_config.json",)),
    Spec("Cursor", "ide", dirs=(".cursor", "Library/Application Support/Cursor", ".config/Cursor",
         "AppData/Roaming/Cursor"), bins=("cursor", "cursor-agent"),
         apps=("/Applications/Cursor.app",), usage=(".cursor", "Library/Application Support/Cursor/User/workspaceStorage",
         ".config/Cursor/User/workspaceStorage"), mcp_files=(".cursor/mcp.json",),
         env=("CURSOR_API_KEY",)),
    Spec("Windsurf", "ide", dirs=(".windsurf", ".codeium/windsurf", "Library/Application Support/Windsurf"),
         bins=("windsurf",), apps=("/Applications/Windsurf.app",), usage=(".codeium/windsurf",),
         mcp_files=(".codeium/windsurf/mcp_config.json",), env=("CODEIUM_API_KEY",)),
    Spec("GitHub Copilot", "ide", dirs=(".config/github-copilot", "AppData/Local/github-copilot"),
         bins=("copilot",), npm=("@github/copilot",), usage=(".config/github-copilot", ".copilot"),
         cred_files=(".config/github-copilot/apps.json", ".config/github-copilot/hosts.json"),
         env=("GITHUB_TOKEN", "GH_TOKEN", "COPILOT_GITHUB_TOKEN")),
    Spec("Aider", "harness", dirs=(".aider",), bins=("aider",), pip=("aider-chat",),
         usage=(".aider", ".aider.chat.history.md"), cred_files=(".aider.conf.yml", ".env"),
         env=("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY")),
    Spec("OpenCode", "harness", dirs=(".opencode", ".config/opencode", ".local/share/opencode"),
         bins=("opencode",), npm=("opencode-ai",), usage=(".local/share/opencode",),
         cred_files=(".local/share/opencode/auth.json",), mcp_files=(".config/opencode/opencode.json",)),
    Spec("Goose", "harness", dirs=(".config/goose", ".local/share/goose"), bins=("goose",),
         usage=(".local/share/goose/sessions",), cred_files=(".config/goose/config.yaml",)),
    Spec("Amp", "harness", dirs=(".config/amp", ".amp", ".local/share/amp"), bins=("amp",),
         npm=("@sourcegraph/amp",), usage=(".local/share/amp",), cred_files=(".local/share/amp/secrets.json",),
         env=("AMP_API_KEY",)),
    Spec("Continue", "ide", dirs=(".continue",), usage=(".continue/sessions",),
         cred_files=(".continue/config.yaml", ".continue/config.json")),
    Spec("Cline / Roo", "ide", dirs=(".cline", ".roo", ".clinerules"),
         usage=(".cline", ".roo")),
    Spec("Zed AI", "ide", dirs=(".config/zed",), bins=("zed",), apps=("/Applications/Zed.app",),
         usage=(".local/share/zed/conversations", "Library/Application Support/Zed"),
         cred_files=(".config/zed/settings.json",)),
    Spec("Kiro", "ide", dirs=(".kiro",), bins=("kiro", "kiro-cli"), apps=("/Applications/Kiro.app",),
         usage=(".kiro",), mcp_files=(".kiro/settings/mcp.json",)),
    Spec("Qwen Code", "harness", dirs=(".qwen",), bins=("qwen",), npm=("@qwen-code/qwen-code",),
         usage=(".qwen/tmp",), cred_files=(".qwen/oauth_creds.json",), env=("DASHSCOPE_API_KEY",)),
    Spec("Crush", "harness", dirs=(".config/crush", ".local/share/crush"), bins=("crush",),
         usage=(".local/share/crush",), cred_files=(".local/share/crush/crush.json",)),
    Spec("Warp", "ide", dirs=("Library/Application Support/dev.warp.Warp-Stable", ".warp"),
         apps=("/Applications/Warp.app",), usage=(".warp",)),
    Spec("Ollama", "runtime", dirs=(".ollama",), bins=("ollama",), apps=("/Applications/Ollama.app",),
         usage=(".ollama/history", ".ollama/logs")),
    Spec("LM Studio", "runtime", dirs=(".lmstudio", ".cache/lm-studio"), bins=("lms",),
         apps=("/Applications/LM Studio.app",), usage=(".lmstudio/conversations",)),
    Spec("OpenAI SDK", "framework", pip=("openai",), npm=("openai",),
         env=("OPENAI_API_KEY", "OPENAI_ORG_ID")),
    Spec("Anthropic SDK", "framework", pip=("anthropic", "claude-agent-sdk"),
         npm=("@anthropic-ai/sdk", "@anthropic-ai/claude-agent-sdk"), env=("ANTHROPIC_API_KEY",)),
    Spec("LangChain / LangGraph", "framework", pip=("langchain", "langgraph", "langchain-core"),
         npm=("langchain", "@langchain/core", "@langchain/langgraph"),
         env=("LANGSMITH_API_KEY", "LANGCHAIN_API_KEY")),
    Spec("LlamaIndex", "framework", pip=("llama-index", "llama-index-core")),
    Spec("CrewAI", "framework", pip=("crewai",), bins=("crewai",)),
    Spec("AutoGen", "framework", pip=("autogen-agentchat", "pyautogen", "autogen-core")),
    Spec("OpenAI Agents SDK", "framework", pip=("openai-agents",), npm=("@openai/agents",)),
    Spec("Google ADK", "framework", pip=("google-adk",), bins=("adk",)),
    Spec("Vercel AI SDK", "framework", npm=("ai",)),
    Spec("Mastra", "framework", npm=("mastra", "@mastra/core")),
    Spec("Pydantic AI", "framework", pip=("pydantic-ai", "pydantic-ai-slim")),
    Spec("Semantic Kernel", "framework", pip=("semantic-kernel",)),
    Spec("smolagents", "framework", pip=("smolagents",)),
    Spec("MCP SDK", "framework", pip=("mcp", "fastmcp"), npm=("@modelcontextprotocol/sdk",)),
    Spec("Hugging Face Hub", "framework", pip=("huggingface-hub",), dirs=(".cache/huggingface",),
         cred_files=(".cache/huggingface/token", ".huggingface/token"), env=("HF_TOKEN", "HUGGINGFACE_API_KEY")),
)
