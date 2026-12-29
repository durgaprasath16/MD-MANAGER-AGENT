"""Agent plugin registry loader, validator, and dynamic skill/agent router for MD."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

AGENT_NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,47}$")


def default_registry_path() -> Path:
    """Locate `agent_plugins.json` in repo checkout or bundled wheel package data."""
    pkg_dir = Path(__file__).resolve().parent
    repo_path = pkg_dir.parent / "skills" / "md-team-lead" / "references" / "agent_plugins.json"
    if repo_path.is_file():
        return repo_path
    return pkg_dir / "data" / "agent_plugins.json"


@dataclass(frozen=True)
class RouteDecision:
    """Structured skill and multi-agent routing plan produced by MD."""

    task: str
    pipeline: str
    requires_daily_awareness: bool
    selected_skills: tuple[str, ...]
    inside_agents: tuple[str, ...]
    plugin_agents: tuple[str, ...]
    builtin_agents: tuple[str, ...]
    mandatory_checker: str = "master-checker-98"
    quality_gate_threshold: float = 9.8
    rationale: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task": self.task,
            "pipeline": self.pipeline,
            "requires_daily_awareness": self.requires_daily_awareness,
            "selected_skills": list(self.selected_skills),
            "inside_agents": list(self.inside_agents),
            "plugin_agents": list(self.plugin_agents),
            "builtin_agents": list(self.builtin_agents),
            "mandatory_checker": self.mandatory_checker,
            "quality_gate_threshold": self.quality_gate_threshold,
            "rationale": list(self.rationale),
        }


@dataclass
class AgentRegistry:
    """In-memory representation of MD's inside, built-in, and connected plugin agents."""

    version: str
    lead: str
    quality_gate_threshold: float
    compulsory_redo_loop: bool
    rate_md_and_subagents: bool
    daily_awareness_schedule: dict[str, Any]
    inside_agents: list[dict[str, Any]]
    builtin_agents: list[dict[str, Any]]
    plugin_agents: list[dict[str, Any]]
    raw: dict[str, Any] = field(repr=False)

    @property
    def all_agents(self) -> list[dict[str, Any]]:
        return [*self.inside_agents, *self.builtin_agents, *self.plugin_agents]

    def count_summary(self) -> dict[str, int]:
        return {
            "inside": len(self.inside_agents),
            "builtin": len(self.builtin_agents),
            "plugins": len(self.plugin_agents),
            "total": len(self.all_agents),
        }

    def get_agent(self, name: str) -> dict[str, Any] | None:
        for agent in self.all_agents:
            if agent.get("name") == name:
                return agent
        return None

    def validate(self) -> list[str]:
        """Return a list of validation errors (empty list means valid)."""
        errors: list[str] = []
        if self.lead != "MD":
            errors.append(f"Expected lead 'MD', found '{self.lead}'.")
        if not (0.0 < self.quality_gate_threshold <= 10.0):
            errors.append(
                f"quality_gate_threshold must be in (0, 10], got {self.quality_gate_threshold}."
            )
        if self.quality_gate_threshold < 9.8:
            errors.append(
                f"Compulsory quality gate threshold must be >= 9.8, got {self.quality_gate_threshold}."
            )
        if not self.compulsory_redo_loop:
            errors.append("compulsory_redo_loop must be enabled (true).")
        if not self.rate_md_and_subagents:
            errors.append("rate_md_and_subagents must be enabled (true).")

        required_inside = {
            "trend-edit-analyzer",
            "script-content-writer",
            "master-checker-98",
        }
        found_inside = {a.get("name") for a in self.inside_agents}
        missing_inside = sorted(required_inside - found_inside)
        if missing_inside:
            errors.append(f"Missing required inside agent(s): {', '.join(missing_inside)}.")

        seen_names: set[str] = set()
        for group_label, agents in (
            ("inside_agents", self.inside_agents),
            ("builtin_agents", self.builtin_agents),
            ("plugin_agents", self.plugin_agents),
        ):
            for idx, agent in enumerate(agents):
                name = agent.get("name")
                if not isinstance(name, str) or not AGENT_NAME_PATTERN.match(name):
                    errors.append(f"{group_label}[{idx}] has invalid agent name: {name!r}.")
                    continue
                if name in seen_names:
                    errors.append(f"Duplicate agent name across registry: {name!r}.")
                seen_names.add(name)
                if not agent.get("role"):
                    errors.append(f"Agent {name!r} is missing a non-empty 'role'.")
                if not agent.get("when_to_use"):
                    errors.append(f"Agent {name!r} is missing 'when_to_use'.")
                if group_label in ("inside_agents", "plugin_agents"):
                    if not agent.get("system_prompt"):
                        errors.append(f"Agent {name!r} is missing 'system_prompt'.")
                if group_label == "inside_agents" and not agent.get("daily_awareness"):
                    errors.append(f"Inside agent {name!r} must have daily_awareness=true.")

        if len(self.plugin_agents) < 10:
            errors.append(
                f"Expected at least 10 connected plugin agents, found {len(self.plugin_agents)}."
            )

        return errors

    def add_plugin_agent(
        self,
        *,
        name: str,
        role: str,
        skills: list[str],
        when_to_use: str,
        system_prompt: str,
        enable_write_tools: bool = True,
        enable_mcp_tools: bool = False,
        enable_subagent_tools: bool = False,
    ) -> dict[str, Any]:
        """Validate and register a new connected plugin agent in memory."""
        if not AGENT_NAME_PATTERN.match(name):
            raise ValueError(
                f"Invalid plugin agent name {name!r}. Use lowercase letters, digits, '-', '_', '.'."
            )
        if self.get_agent(name) is not None:
            raise ValueError(f"Agent {name!r} already exists in registry.")
        if not role.strip() or not when_to_use.strip() or not system_prompt.strip():
            raise ValueError("role, when_to_use, and system_prompt must be non-empty.")

        entry: dict[str, Any] = {
            "name": name,
            "role": role.strip(),
            "skills": list(skills),
            "enable_write_tools": bool(enable_write_tools),
            "enable_mcp_tools": bool(enable_mcp_tools),
            "enable_subagent_tools": bool(enable_subagent_tools),
            "when_to_use": when_to_use.strip(),
            "system_prompt": system_prompt.strip(),
        }
        self.plugin_agents.append(entry)
        self.raw["plugin_agents"] = self.plugin_agents
        return entry

    def save(self, path: Path | None = None) -> Path:
        target = path or default_registry_path()
        errors = self.validate()
        if errors:
            raise ValueError(f"Cannot save invalid registry: {'; '.join(errors)}")
        target.write_text(json.dumps(self.raw, indent=2) + "\n", encoding="utf-8")
        return target


def load_registry(path: Path | None = None) -> AgentRegistry:
    """Load and parse MD's agent plugin registry JSON."""
    target = path or default_registry_path()
    if not target.is_file():
        raise FileNotFoundError(f"Agent registry not found at {target}")
    data = json.loads(target.read_text(encoding="utf-8"))
    return AgentRegistry(
        version=str(data.get("version", "")),
        lead=str(data.get("lead", "")),
        quality_gate_threshold=float(data.get("quality_gate_threshold", 0.0)),
        compulsory_redo_loop=bool(data.get("compulsory_redo_loop", False)),
        rate_md_and_subagents=bool(data.get("rate_md_and_subagents", False)),
        daily_awareness_schedule=dict(data.get("daily_awareness_schedule", {})),
        inside_agents=list(data.get("inside_agents", [])),
        builtin_agents=list(data.get("builtin_agents", [])),
        plugin_agents=list(data.get("plugin_agents", [])),
        raw=data,
    )


_ROUTE_RULES: tuple[tuple[str, tuple[str, ...], tuple[str, ...], tuple[str, ...], tuple[str, ...], bool, str], ...] = (
    # (key, keywords, skills, inside_agents, plugin_agents, daily_awareness, reason)
    (
        "trend",
        ("trend", "trending", "trends", "b-roll", "broll", "meme", "memes", "caption", "captions", "reel", "reels", "short", "shorts", "tiktok", "soundtrack", "fx", "transition", "transitions", "viral"),
        ("video-editor-guy", "vedio-man", "voice-guy"),
        ("trend-edit-analyzer",),
        ("video-editor-agent",),
        True,
        "Matched social media trend / B-roll / meme / edit-style cues -> Inside Agent 1 (`trend-edit-analyzer`).",
    ),
    (
        "script",
        ("script", "scripts", "dialogue", "dialogues", "dialog", "joke", "jokes", "comedy", "news", "current affairs", "story", "hook", "hooks", "content"),
        ("voice-guy",),
        ("script-content-writer",),
        (),
        True,
        "Matched script / dialogue / news / humor cues -> Inside Agent 2 (`script-content-writer`).",
    ),
    (
        "voice",
        ("voice", "voiceover", "voiceovers", "tts", "dub", "dubbing", "tamil", "tanglish", "hinglish", "sfx", "bgm", "audio", "podcast", "lufs"),
        ("voice-guy",),
        (),
        ("voice-audio-agent",),
        False,
        "Matched voiceover / dubbing / SFX / BGM cues -> `voice-guy` + `voice-audio-agent`.",
    ),
    (
        "video_nle",
        ("video edit", "edit video", "nle", "lut", "luts", "bokeh", "matting", "cinematic", "subtitle", "subtitles"),
        ("video-editor-guy",),
        ("trend-edit-analyzer",),
        ("video-editor-agent",),
        True,
        "Matched pro video editing cues -> `video-editor-guy` + `video-editor-agent`.",
    ),
    (
        "video_ffmpeg",
        ("trim", "cut", "merge", "concat", "reframe", "gif", "gifs", "ffmpeg", "slow-mo"),
        ("vedio-man",),
        (),
        ("video-editor-agent",),
        False,
        "Matched fast headless FFmpeg post-production cues -> `vedio-man` + `video-editor-agent`.",
    ),
    (
        "3d_anim",
        ("3d", "blender", "bpy", "animated video", "parallax"),
        ("avg-skill",),
        (),
        ("animator-3d-agent",),
        False,
        "Matched 3D animation / Blender cues -> `avg-skill` + `animator-3d-agent`.",
    ),
    (
        "frontend",
        ("web app", "website", "landing page", "react", "next.js", "vite", "frontend", "css", "ui", "tailwind"),
        ("web-app-development", "programming-guy"),
        (),
        ("frontend-agent", "qa-tester-agent"),
        False,
        "Matched web UI / frontend cues -> `web-app-development` + `frontend-agent`.",
    ),
    (
        "backend",
        ("api", "apis", "backend", "server", "database", "sql", "python", "node", "bug", "bugs", "debug", "refactor", "cli", "test", "tests", "architecture"),
        ("programming-guy",),
        (),
        ("architect-agent", "backend-agent", "qa-tester-agent"),
        False,
        "Matched backend / architecture / debugging cues -> `programming-guy` + engineering plugins.",
    ),
    (
        "security",
        ("security", "audit", "hardening", "owasp", "rls", "cors", "auth", "secret", "secrets", "rate limit", "xss", "vulnerability"),
        ("security-audit-fix",),
        (),
        ("security-agent",),
        False,
        "Matched security / hardening cues -> `security-audit-fix` + `security-agent`.",
    ),
    (
        "github",
        ("github", "pull request", "pr", "issue", "issues", "ci", "actions", "release", "repo", "commit", "push"),
        ("github",),
        (),
        ("github-ops-agent",),
        False,
        "Matched GitHub / CI / repo cues -> `github` + `github-ops-agent`.",
    ),
    (
        "devops",
        ("setup", "install", "docker", "env", "dependency", "dependencies", "build fail"),
        ("env-setup",),
        (),
        ("devops-env-agent",),
        False,
        "Matched environment / build setup cues -> `env-setup` + `devops-env-agent`.",
    ),
    (
        "visual_ui",
        ("dashboard", "diagram", "diagrams", "chart", "charts", "visual", "widget", "interactive html"),
        ("generative_ui",),
        (),
        ("visual-ui-agent",),
        False,
        "Matched interactive visualization / dashboard cues -> `generative_ui` + `visual-ui-agent`.",
    ),
    (
        "customize",
        ("skill", "skills", "plugin", "plugins", "subagent", "subagents", "customization", "hook", "hooks", "rule", "rules"),
        ("agy-customizations",),
        (),
        ("customization-agent",),
        False,
        "Matched Antigravity skill/plugin customization cues -> `agy-customizations` + `customization-agent`.",
    ),
)


def _keyword_matches(text: str, keyword: str) -> bool:
    """Match a routing keyword on word/token boundaries to prevent substring false positives."""
    pattern = rf"(?<!\w){re.escape(keyword.strip())}(?!\w)"
    return re.search(pattern, text) is not None


def route_task(task: str, registry: AgentRegistry | None = None) -> RouteDecision:
    """Deterministically route any assigned task to the optimal skills & MD agents."""
    cleaned = task.strip()
    if not cleaned:
        raise ValueError("Task description must be non-empty.")

    reg = registry or load_registry()
    lowered = cleaned.lower()

    skills: list[str] = []
    inside: list[str] = []
    plugins: list[str] = []
    builtins: list[str] = []
    rationale: list[str] = []
    daily_awareness = False
    matched_keys: set[str] = set()

    def _add_unique(target: list[str], items: tuple[str, ...] | list[str]) -> None:
        for item in items:
            if item not in target:
                target.append(item)

    for key, keywords, r_skills, r_inside, r_plugins, r_daily, reason in _ROUTE_RULES:
        if any(_keyword_matches(lowered, kw) for kw in keywords):
            matched_keys.add(key)
            _add_unique(skills, r_skills)
            _add_unique(inside, r_inside)
            _add_unique(plugins, r_plugins)
            if r_daily:
                daily_awareness = True
            rationale.append(reason)

    if any(_keyword_matches(lowered, k) for k in ("browse", "live site", "localhost", "open page", "e2e")):
        _add_unique(builtins, ("browser",))
        rationale.append("Matched live browser/UI inspection cues -> built-in `browser` agent.")

    if any(_keyword_matches(lowered, k) for k in ("codebase", "survey", "research", "explore repo")):
        _add_unique(builtins, ("research",))
        rationale.append("Matched deep codebase research cues -> built-in `research` agent.")

    # Default fallback if no narrow domain keyword hit
    if not skills and not plugins and not inside:
        _add_unique(skills, ("md-team-lead", "programming-guy"))
        _add_unique(plugins, ("architect-agent", "backend-agent"))
        rationale.append("General project request -> default MD orchestration + `programming-guy`.")

    # Compulsory Inside Agent 3 gate on EVERY task
    _add_unique(inside, ("master-checker-98",))

    media_keys = {"trend", "script", "voice", "video_nle", "video_ffmpeg", "3d_anim"}
    eng_keys = {"frontend", "backend", "security", "github", "devops", "visual_ui", "customize"}

    has_media = bool(matched_keys & media_keys)
    has_eng = bool(matched_keys & eng_keys)
    if has_media and has_eng:
        pipeline = "hybrid-media-engineering"
    elif has_media:
        pipeline = "viral-media-production"
    else:
        pipeline = "software-engineering"

    return RouteDecision(
        task=cleaned,
        pipeline=pipeline,
        requires_daily_awareness=daily_awareness,
        selected_skills=tuple(skills),
        inside_agents=tuple(inside),
        plugin_agents=tuple(plugins),
        builtin_agents=tuple(builtins),
        mandatory_checker="master-checker-98",
        quality_gate_threshold=reg.quality_gate_threshold,
        rationale=tuple(rationale),
    )
