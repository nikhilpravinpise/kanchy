"""Turn the command line a Claude session was started with into the one that reopens it."""

# Launch choices worth keeping. Anything else, including the opening prompt, is left out.
SWITCHES = {
    "--dangerously-skip-permissions", "--allow-dangerously-skip-permissions", "--verbose", "--ide",
    "--strict-mcp-config", "--bare", "--chrome", "--no-chrome", "--safe-mode", "--disable-slash-commands",
    "--brief",
}
ONE_VALUE = {
    "--model", "--permission-mode", "--settings", "--agent", "--effort", "--append-system-prompt",
    "--system-prompt", "--fallback-model", "--setting-sources", "--name", "-n",
}
MANY_VALUES = {
    "--add-dir", "--mcp-config", "--allowedTools", "--allowed-tools", "--disallowedTools",
    "--disallowed-tools", "--tools", "--betas", "--plugin-dir",
}


def is_one_shot(cmdline):
    """`claude -p` answers once and exits: nothing to bring back."""
    return any(a in ("-p", "--print") for a in cmdline[1:])


def _printable(text):
    return text.isprintable()


def resume_argv(cmdline, session_id, permission_mode=None):
    """argv for herdr-core to run after a restart. Nothing in it sends a message."""
    kept = []
    args = list(cmdline[1:])
    i = 0
    while i < len(args):
        arg = args[i]
        name, has_value, value = arg.partition("=")
        group = [arg]
        i += 1
        if name in ONE_VALUE and not has_value and i < len(args):
            group.append(args[i])
            i += 1
        elif name in MANY_VALUES and not has_value:
            while i < len(args) and not args[i].startswith("-"):
                group.append(args[i])
                i += 1
        if name not in SWITCHES | ONE_VALUE | MANY_VALUES:
            continue
        if permission_mode and name == "--permission-mode":
            continue
        if all(_printable(part) for part in group):
            kept.extend(group)
    if permission_mode and permission_mode != "default":
        kept.extend(["--permission-mode", permission_mode])
    return ["claude", "--resume", session_id, *kept]
