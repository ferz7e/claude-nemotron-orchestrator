#!/usr/bin/env python3
# Remote guard: Claude Code PreToolUse hook (called through hooks/guard, which fails closed).
# Blocks actions on REMOTE code (git push/pull, gh writes, publish, deploy, HTTP writes, ssh/scp,
# cloud CLIs), MCP tools that write remotely, and changes to this plugin's own protection.
# Reading or copying protected files OUT is allowed; modifying them is not.
# Exit 2 = block (reason on stderr, Claude reads it). Exit 0 = allow.
import json, os, re, shlex, sys

def block(reason):
    sys.stderr.write(
        "🛑 BLOCKED by remote guard: " + reason + "\n"
        "This action touches remote code or the guard's own configuration. "
        "Do not try another way to do it: finish your local work and ask the user "
        "to do it themselves from their terminal.\n")
    sys.exit(2)

try:
    data = json.load(sys.stdin)
except Exception:
    block("could not read the tool call (invalid input); blocking for safety.")
tool = data.get("tool_name", "") or ""
ti = data.get("tool_input", {}) or {}
HOME = os.path.expanduser("~")
ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# ---------- Protected paths (the guard's own barrier) ----------
PROTECTED = [
    r"\.claude[^/\s]*/settings(\.local)?\.json",        # user, profile and project settings (enabledPlugins, hooks)
    r"\.claude[^/\s]*/plugins(/|\b)",                    # installed plugins (this guard lives there)
    r"\.nemotron-orchestrator(/|\b)",                    # state, logs, snapshots, metrics
    r"\.orchestrator-private\b",                         # privacy marker
    r"\.config/opencode/opencode\.jsonc?",               # user's OpenCode config
    r"managed-settings\.json",
]
EXTRA = [ROOT]
if os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR"):
    EXTRA.append(os.path.realpath(os.path.expanduser(os.environ["CLAUDE_CODE_PLUGIN_CACHE_DIR"])))

def is_protected(text):
    t = text.replace(HOME, "~")
    if any(re.search(p, t) for p in PROTECTED):
        return True
    return any(e and e != "/" and (e in text or e.replace(HOME, "~") in t) for e in EXTRA)

if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
    path = ti.get("file_path") or ti.get("notebook_path") or ""
    real = os.path.realpath(os.path.expanduser(path)) if path else ""
    if is_protected(path) or (real and is_protected(real)):
        block(f"modifying '{path}' (guard or plugin configuration).")
    sys.exit(0)

# ---------- MCP tools that write remotely ----------
if tool.startswith("mcp__"):
    name = tool.lower()
    if re.search(r"(push|merge|delete|create_or_update|update_file|create_file|create_pull|"
                 r"create_release|create_branch|create_repo|fork|publish|deploy|create_commit|"
                 r"update_pull|update_issue|create_issue|add_comment)", name) \
       and re.search(r"(github|gitlab|bitbucket|git|vercel|netlify|npm|deploy)", name):
        block(f"tool '{tool}' (writes to a remote service).")
    sys.exit(0)

if tool != "Bash":
    sys.exit(0)

cmd = ti.get("command", "") or ""

# ---------- Shell parsing helpers ----------
KEYWORDS = {"do", "then", "else", "elif", "if", "until", "{", "(", "!", "time"}
ASSIGNERS = {"export", "local", "declare", "typeset", "readonly"}
WRAPPERS = {"sudo", "env", "command", "nohup", "time", "exec", "nice", "xargs", "builtin",
            "caffeinate", "stdbuf", "timeout", "gtimeout"}
LAUNCHERS = {("npx",), ("bunx",), ("pnpx",), ("pnpm", "dlx"), ("yarn", "dlx"), ("pnpm", "exec"),
             ("npm", "exec"), ("yarn", "exec")}

def tokens(seg):
    try:
        return shlex.split(seg, posix=True)
    except ValueError:
        return seg.split()

def segments(text):
    # Split on ; && || | & and newlines (outside quotes): approximate but safe.
    parts, buf, q = [], "", None
    for c in text:
        if q:
            buf += c
            if c == q: q = None
        elif c in "'\"":
            q = c; buf += c
        elif c in ";\n|&":
            parts.append(buf); buf = ""
        else:
            buf += c
    parts.append(buf)
    return [p.strip() for p in parts if p.strip()]

def subcommands(text):
    return re.findall(r"\$\(([^()]*)\)", text) + re.findall(r"`([^`]*)`", text)

def without_subcommands(text):
    return re.sub(r"`[^`]*`", "``", re.sub(r"\$\([^()]*\)", "$()", text))

def is_own(tok0):
    # This plugin's own commands: bare 'nemo'/'orq' (on PATH via the plugin's bin/) or inside the plugin root
    if tok0 in ("nemo", "orq"):
        return True
    p = os.path.realpath(os.path.expanduser(tok0))
    return p in (os.path.join(ROOT, "bin", "nemo"), os.path.join(ROOT, "bin", "orq"))

def strip_heredocs(text):
    # Drop the BODY of heredocs fed to nemo/orq (it is task text, not commands).
    # Heredocs of any other command are kept (they may be executed, e.g. bash <<EOF).
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        out.append(l)
        m = re.search(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1", l)
        if m:
            t = tokens(l.split("<<", 1)[0])
            while t and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t[0]) or t[0] in KEYWORDS):
                t = t[1:]
            if t and is_own(t[0]):
                end = m.group(2)
                j = i + 1
                while j < len(lines) and lines[j].strip() != end:
                    j += 1
                out.append(end)
                i = j + 1
                continue
        i += 1
    return "\n".join(out)

cmd = strip_heredocs(cmd)

# ---------- Remote actions ----------
GIT_OPTS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path",
                       "--config-env", "--super-prefix"}
GIT_BUILTINS = {"add", "am", "apply", "archive", "bisect", "blame", "branch", "bundle", "cat-file", "checkout",
                "cherry", "cherry-pick", "clean", "clone", "commit", "config", "describe", "diff", "difftool",
                "fetch", "format-patch", "fsck", "gc", "grep", "hash-object", "help", "init", "log", "ls-files",
                "ls-remote", "ls-tree", "merge", "merge-base", "mergetool", "mv", "notes", "prune", "rebase",
                "reflog", "remote", "reset", "restore", "rev-list", "rev-parse", "revert", "rm", "shortlog",
                "show", "show-ref", "sparse-checkout", "stash", "status", "submodule", "switch", "tag",
                "update-index", "update-ref", "verify-commit", "version", "worktree", "write-tree", "lfs",
                "subtree", "push", "pull", "send-pack", "send-email", "request-pull", "maintenance",
                "range-diff", "whatchanged"}
GH_READ = {
    "pr": {"view", "list", "status", "diff", "checks"},
    "issue": {"view", "list", "status"},
    "run": {"view", "list", "watch"},
    "repo": {"view", "list"},
    "release": {"view", "list"},
    "workflow": {"view", "list"},
    "auth": {"status"},
    "search": None, "browse": None, "status": None, "help": None, "--version": None, "version": None,
}
DEPLOY = {
    "vercel": ("all_but", {"dev", "whoami", "ls", "list", "logs", "inspect", "help", "--version", "-v", "env"}),
    "netlify": ("these", {"deploy"}),
    "firebase": ("these", {"deploy", "hosting:channel:deploy", "functions:delete"}),
    "fly": ("these", {"deploy", "destroy"}), "flyctl": ("these", {"deploy", "destroy"}),
    "railway": ("these", {"up", "deploy", "down"}),
    "wrangler": ("these", {"deploy", "publish", "delete"}),
    "terraform": ("these", {"apply", "destroy", "import"}),
    "tofu": ("these", {"apply", "destroy", "import"}),
    "pulumi": ("these", {"up", "update", "destroy"}),
    "kubectl": ("these", {"apply", "delete", "replace", "rollout", "scale", "patch", "edit", "create", "set"}),
    "helm": ("these", {"install", "upgrade", "uninstall", "rollback", "delete"}),
    "serverless": ("these", {"deploy", "remove"}), "sls": ("these", {"deploy", "remove"}),
    "eb": ("these", {"deploy", "terminate"}),
    "heroku": ("these", {"releases:rollback", "apps:destroy"}),
    "docker": ("these", {"push"}), "podman": ("these", {"push"}),
    "twine": ("these", {"upload"}), "gem": ("these", {"push", "yank"}),
    "cargo": ("these", {"publish", "yank"}), "poetry": ("these", {"publish"}),
    "npm": ("these", {"publish", "unpublish", "deprecate", "dist-tag"}),
    "pnpm": ("these", {"publish"}), "yarn": ("these", {"publish", "npm"}), "bun": ("these", {"publish"}),
}
SHELLS = {"sh", "bash", "zsh", "dash", "fish"}
LOCAL_HOSTS = re.compile(r"^(localhost|127\.\d+\.\d+\.\d+|0\.0\.0\.0|\[?::1\]?|host\.docker\.internal|"
                         r"[\w.-]+\.(local|localhost|test))$", re.I)
CURL_DATA = {"-d", "--data", "--data-raw", "--data-binary", "--data-urlencode", "--data-ascii", "--json",
             "-F", "--form", "--form-string", "-T", "--upload-file"}
CURL_WITH_VALUE = CURL_DATA | {"-X", "--request", "-H", "--header", "-u", "--user", "-o", "--output", "-A",
                               "--user-agent", "-e", "--referer", "-b", "--cookie", "-c", "--cookie-jar",
                               "-m", "--max-time", "--connect-timeout", "-w", "--write-out", "-x", "--proxy",
                               "--cacert", "--cert", "--key", "-K", "--config", "-r", "--range", "--retry"}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CLOUD_VERBS = re.compile(r"^(deploy|delete|create|update|put|sync|cp|mv|rm|rb|apply|up|push|submit|set|start|"
                         r"stop|restart|scale|publish|invoke|import|replace|patch|remove|terminate|reboot|"
                         r"ssh|scp|attach|detach|enable|disable|run-|exec|upload)", re.I)
CLAUDE_READ = {"--version", "-v", "--help", "-h", "doctor"}
OPENCODE_READ = {"--version", "-v", "--help", "-h", "models", "agent", "auth", "stats"}
visited = set()

def git_alias(name):
    import subprocess
    try:
        r = subprocess.run(["git", "config", "--get", f"alias.{name}"], capture_output=True, text=True, timeout=3)
        return r.stdout.strip()
    except Exception:
        return ""

def host_of(arg):
    m = re.match(r"^(?:[a-z][a-z0-9+.-]*://)?(?:[^@/\s]+@)?(\[[^\]]+\]|[^/:\s?#]+)", arg, re.I)
    return m.group(1) if m else ""

def check_http(exe, args, where):
    writes, urls, i = False, [], 0
    if exe == "curl":
        while i < len(args):
            a = args[i]
            op = a.split("=", 1)[0]
            short_x = a.startswith("-X") and len(a) > 2
            if op in CURL_DATA or (a.startswith(("-d", "-F", "-T")) and len(a) > 2 and not a.startswith("--")):
                writes = True
            if op in ("-X", "--request") or short_x:
                method = a[2:] if short_x else (a.split("=", 1)[1] if "=" in a else (args[i + 1] if i + 1 < len(args) else ""))
                if method.upper() in WRITE_METHODS:
                    writes = True
            if op in CURL_WITH_VALUE and "=" not in a and not short_x:
                i += 2; continue
            if not a.startswith("-"):
                urls.append(a)
            i += 1
    elif exe == "wget":
        for a in args:
            op = a.split("=", 1)[0]
            if op in ("--post-data", "--post-file", "--body-data", "--body-file"):
                writes = True
            if op == "--method" and a.split("=", 1)[-1].upper() in WRITE_METHODS:
                writes = True
            if not a.startswith("-"):
                urls.append(a)
    else:   # httpie / xh: http [METHOD] URL [items]
        pos = [a for a in args if not a.startswith("-")]
        if pos and pos[0].upper() in WRITE_METHODS:
            writes, pos = True, pos[1:]
        if len(pos) > 1 and any(re.match(r"^[\w.-]+(:=|=|@)", p) for p in pos[1:]):
            writes = True
        urls = pos[:1]
    if not writes:
        return
    hosts = [host_of(u) for u in urls if host_of(u)]
    if not hosts or any(not LOCAL_HOSTS.match(h) for h in hosts):
        block(f"'{exe}' sending data to a remote server{where} (only localhost is allowed).")

def check_script(path, depth):
    path = os.path.expanduser(path)
    try:
        real = os.path.realpath(path)
        if real in visited or not os.path.isfile(real) or os.path.getsize(real) > 300_000:
            return
        visited.add(real)
        with open(real, encoding="utf-8", errors="ignore") as f:
            content = f.read()
    except Exception:
        return
    check(content, depth + 1, origin=f"script {path}")

def check_npm_script(name, depth):
    try:
        with open("package.json", encoding="utf-8") as f:
            scripts = json.load(f).get("scripts", {})
    except Exception:
        return
    for key in (f"pre{name}", name, f"post{name}"):
        if key in scripts:
            check(scripts[key], depth + 1, origin=f"package.json script '{key}'")

def check_tokens(t, depth, origin):
    where = f" (inside {origin})" if origin else ""
    while t and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t[0]) or os.path.basename(t[0]) in WRAPPERS
                 or t[0] in KEYWORDS):
        t = t[1:]
        while t and t[0].startswith("-") and len(t) > 1:
            t = t[1:]
    if not t:
        return
    for l in LAUNCHERS:
        if tuple(t[:len(l)]) == l:
            t = t[len(l):]
            break
    if not t:
        return
    exe = os.path.basename(t[0])
    args = t[1:]

    if exe in SHELLS:
        if "-c" in args:
            i = args.index("-c")
            if i + 1 < len(args):
                check(args[i + 1], depth + 1, origin=f"{exe} -c")
        else:
            for a in args:
                if not a.startswith("-"):
                    check_script(a, depth); break
        return
    if exe == "eval":
        check(" ".join(args), depth + 1, origin="eval"); return
    if t[0].startswith(("./", "/", "~/")):
        if t[0].endswith((".sh", ".bash", ".zsh")) or os.path.isfile(os.path.expanduser(t[0])):
            check_script(t[0], depth)

    if exe == "git":
        i = 0
        while i < len(args) and args[i].startswith("-"):
            op = args[i].split("=")[0]
            if (op == "-c" and i + 1 < len(args) and args[i + 1].lower().startswith("alias.")) or \
               (args[i].startswith("-c") and "alias." in args[i].lower()):
                block(f"'git -c alias.…'{where} (an alias can hide push/pull).")
            i += 2 if (op in GIT_OPTS_WITH_VALUE and "=" not in args[i]) else 1
        sub = args[i] if i < len(args) else ""
        rest = args[i + 1:]
        if sub in ("push", "pull", "send-pack", "send-email", "request-pull"):
            block(f"'git {sub}'{where}.")
        if sub in ("subtree", "lfs") and any(r in ("push", "pull") for r in rest):
            block(f"'git {sub} push/pull'{where}.")
        if sub == "remote" and rest[:1] in (["set-url"], ["add"], ["remove"], ["rm"], ["rename"]):
            block(f"'git remote {rest[0]}'{where} (changes where the remote points).")
        if sub == "config" and any(a.lower().startswith("alias.") for a in rest):
            if not any(a in {"--get", "--get-all", "--get-regexp", "-l", "--list", "--show-origin"} for a in rest):
                block(f"creating or changing a git alias{where} (it can hide push/pull).")
        if sub and not sub.startswith("-") and sub not in GIT_BUILTINS:
            value = git_alias(sub)
            if value:
                if value.startswith("!"):
                    check(value[1:], depth + 1, origin=f"git alias '{sub}'")
                elif value.split()[0] in ("push", "pull", "send-pack", "send-email"):
                    block(f"git alias '{sub}' = '{value}'{where}.")
        return

    if exe == "gh":
        group = args[0] if args else ""
        action = args[1] if len(args) > 1 else ""
        if group == "api":
            if any(a.split("=")[0] in {"-X", "--method", "-f", "-F", "--field", "--raw-field", "--input"} for a in args[1:]):
                block(f"'gh api' with a write method or data{where}.")
            return
        if group in GH_READ:
            allowed = GH_READ[group]
            if allowed is None or action in allowed:
                return
        block(f"'gh {group} {action}'{where} (GitHub CLI: read-only commands only).")

    # Other agent CLIs could run without this guard: only read-only uses are allowed
    if exe == "claude":
        if not args or not (args[0] in CLAUDE_READ or args[:2] in (["plugin", "list"], ["plugin", "details"],
                                                                     ["plugin", "validate"], ["mcp", "list"])):
            block(f"running 'claude {' '.join(args[:2])}'{where} (a nested session or plugin change could bypass the guard).")
    if exe == "opencode" and (not args or args[0] not in OPENCODE_READ):
        block(f"running 'opencode {' '.join(args[:1])}'{where} (use nemo, which runs OpenCode with the restricted worker).")

    if exe in ("npm", "pnpm", "yarn", "bun") and args:
        if args[0] in ("run", "run-script") and len(args) > 1:
            check_npm_script(args[1], depth)
        elif exe in ("pnpm", "yarn") and not args[0].startswith("-"):
            check_npm_script(args[0], depth)

    if exe in DEPLOY:
        mode, group = DEPLOY[exe]
        sub = next((a for a in args if not a.startswith("-")), "")
        if mode == "these" and sub in group:
            block(f"'{exe} {sub}'{where} (publishes or deploys).")
        if mode == "all_but" and sub not in group:
            block(f"'{exe} {sub}'{where} (deploys).")

    if exe in ("curl", "wget", "http", "https", "xh", "xhs"):
        check_http(exe, args, where)

    if exe in ("ssh", "mosh", "sftp", "scp", "telnet"):
        if not (exe == "ssh" and args[:1] in (["-V"], ["-G"])):
            block(f"'{exe}'{where} (connection or copy to a remote server).")
    if exe == "rsync":
        targets = [a for a in args if not a.startswith("-")]
        if any(a.startswith("rsync://") or re.match(r"^[^/\s]*[^/\s\\]:", a) for a in targets):
            block(f"'rsync' to/from a remote server{where}.")

    if exe in ("aws", "gcloud", "az", "doctl", "gsutil", "supabase", "linode-cli"):
        if any(CLOUD_VERBS.match(a) for a in args if not a.startswith("-")):
            block(f"'{exe}' with an action that changes the cloud{where} (read-only queries only).")

def check(text, depth=0, origin=""):
    if depth > 6:
        return
    for sub in subcommands(text):
        check(sub, depth + 1, origin="$(…)")
    for seg in segments(text):
        check_tokens(tokens(seg), depth, origin)

# ---------- Changes to protected paths through Bash ----------
READ_ONLY = {"cat", "less", "more", "head", "tail", "grep", "egrep", "fgrep", "rg", "ls", "stat",
             "wc", "file", "diff", "cmp", "jq", "bat", "shasum", "sha256sum", "md5", "md5sum",
             "od", "xxd", "hexdump", "test", "[", "realpath", "readlink", "basename", "dirname",
             "du", "echo", "printf"}
# Commands that EXECUTE what they receive: with a protected path in the same command,
# a "reader's" output could become an order (echo "rm …" | bash).
EXECUTORS = {"xargs", "parallel", "sh", "bash", "zsh", "dash", "fish", "eval", "source", ".",
             "python", "python3", "perl", "ruby", "node", "osascript", "while", "read", "find"}
CONTENT_READERS = {"cat", "jq"}   # inside X=$(…), only readers that return CONTENT (not paths)
MSG = ("modifying the guard or plugin configuration from the shell. "
       "If needed, the user must do it themselves (with '!' or in their own terminal).")

def first_exe(seg):
    t = tokens(without_subcommands(seg))
    while t and (t[0] in KEYWORDS or t[0] in ASSIGNERS or os.path.basename(t[0]) in WRAPPERS
                 or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t[0])):
        if os.path.basename(t[0]) in EXECUTORS:   # xargs is both wrapper and executor
            return os.path.basename(t[0])
        t = t[1:]
        while t and t[0].startswith("-") and len(t) > 1:
            t = t[1:]
    return os.path.basename(t[0]) if t else ""

def protected_redirect(seg):
    for m in re.finditer(r"(?:\d|&)?>>?\|?\s*([^\s;|&]+)", seg):
        if is_protected(m.group(1)):
            return True
    return False

def check_protection(text, depth=0):
    if depth > 6 or not is_protected(text):
        return
    for seg in segments(text) + subcommands(text):
        if first_exe(seg) in EXECUTORS:
            block(MSG)
    for sub in subcommands(text):
        check_protection(sub, depth + 1)
    for seg in segments(text):
        if not is_protected(seg):
            continue
        plain = without_subcommands(seg)
        if protected_redirect(plain):
            block(MSG)
        t = tokens(plain)
        while t and (t[0] in KEYWORDS or t[0] in ASSIGNERS):
            t = t[1:]
        if all(re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", x) for x in t):
            if is_protected(plain):
                block(MSG)        # X=<protected>; rm $X
            for sub in subcommands(seg):
                if is_protected(sub) and first_exe(sub) not in CONTENT_READERS:
                    block(MSG)    # X=$(echo <protected>); rm $X
            continue
        while t and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t[0]) and not is_protected(t[0]):
            t = t[1:]
        if not t:
            continue
        if is_own(t[0]):
            if any(is_protected(a) for a in t[1:]):
                block("passing protected paths to nemo/orq.")
            continue
        exe = os.path.basename(t[0])
        args = t[1:]
        if exe in READ_ONLY:
            continue
        if exe == "cp":
            dest = None
            for i, a in enumerate(args):
                if a in ("-t", "--target-directory") and i + 1 < len(args):
                    dest = args[i + 1]
                elif a.startswith("--target-directory="):
                    dest = a.split("=", 1)[1]
            plain_args = [a for a in args if not a.startswith("-")]
            if dest is None and plain_args:
                dest = plain_args[-1]
            if dest is not None and not is_protected(dest) and len(plain_args) >= 2:
                continue      # copying OUT of a protected path = reading
        block(MSG)

check_protection(cmd)
check(cmd)
sys.exit(0)
