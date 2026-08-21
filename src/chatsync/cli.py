"""CLI entrypoint for chatsync."""

from __future__ import annotations

import click
from chatstyle import add_tree_option

from chatsync import __version__


@click.group(name="chatsync", invoke_without_command=True)
@click.version_option(__version__, prog_name="chatsync")
@add_tree_option(renderer_options={"root_name": "chatsync"})
@click.pass_context
def main(ctx: click.Context) -> None:
    """ChatArch synchronization tooling CLI."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


if __name__ == "__main__":
    main()
