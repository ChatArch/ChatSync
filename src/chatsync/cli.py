"""CLI entrypoint for chatsync."""

from __future__ import annotations

import click

from chatsync import __version__


_TREE_PARAM_PURPOSES = {
    "help": "Show CLI help and registered options.",
    "version": "Print the current package version.",
    "show_tree": "Print the registered CLI tree.",
}


def _purpose(command: click.Command) -> str:
    if command.short_help:
        return command.short_help.rstrip(".") + "."
    if command.help:
        return command.help.strip().splitlines()[0].rstrip(".") + "."
    return "Registered command."


def _param_signature(param: click.Parameter) -> str:
    if isinstance(param, click.Option):
        visible_opts = [opt for opt in param.opts if opt.startswith("--")]
        flag = visible_opts[0] if visible_opts else param.opts[0]
        if param.is_flag:
            return flag
        metavar = param.make_metavar(click.Context(click.Command("_"))).strip()
        return f"{flag} {metavar}"
    return param.make_metavar(click.Context(click.Command("_"))).strip()


def _param_purpose(param: click.Parameter) -> str:
    explicit = _TREE_PARAM_PURPOSES.get(param.name or "")
    if explicit:
        return explicit
    help_text = getattr(param, "help", None)
    if help_text:
        return str(help_text).rstrip(".") + "."
    return "CLI parameter."


def render_command_tree(command: click.Command, name: str) -> str:
    """Render a compact tree from the registered Click command surface."""

    rows: list[tuple[str, str]] = []
    for param in command.params:
        if getattr(param, "hidden", False):
            continue
        rows.append((_param_signature(param), _param_purpose(param)))
    rows.append(("--help", _TREE_PARAM_PURPOSES["help"]))

    if isinstance(command, click.Group):
        for child_name in sorted(command.commands):
            rows.append((child_name, _purpose(command.commands[child_name])))

    lines = [f"{name}  # {_purpose(command)}"]
    for index, (label, purpose) in enumerate(rows):
        connector = "└──" if index == len(rows) - 1 else "├──"
        lines.append(f"{connector} {label}  # {purpose}")
    return "\n".join(lines)


@click.group(invoke_without_command=True)
@click.version_option(__version__, prog_name="chatsync")
@click.option("--tree", "show_tree", is_flag=True, is_eager=True, help="Print the registered CLI tree.")
@click.pass_context
def main(ctx: click.Context, show_tree: bool) -> None:
    """ChatArch synchronization tooling CLI."""
    if show_tree:
        click.echo(render_command_tree(ctx.command, "chatsync"))
        ctx.exit(0)


if __name__ == "__main__":
    main()
