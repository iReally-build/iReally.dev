"""Admin commands. Creators use the Studio; channels made here skip approval.

Run: uv run python -m app.cli --help"""

import argparse
import asyncio
import sys

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal, engine
from app.schemas.studio import MAX_HIGHLIGHT_SECONDS
from app.services.channels import create_channel
from app.services.errors import ServiceError
from app.services.projects import create_project
from app.services.users import set_admin
from app.services.videos import add_video


def highlight_seconds(text: str) -> int:
    """The same limits the Studio applies, for the --highlight option."""
    seconds = int(text)
    if not 1 <= seconds <= MAX_HIGHLIGHT_SECONDS:
        raise argparse.ArgumentTypeError(f"must be 1 to {MAX_HIGHLIGHT_SECONDS} seconds")
    return seconds


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    commands = parser.add_subparsers(dest="command", required=True)

    channel = commands.add_parser("create-channel", help="create an approved channel")
    channel.add_argument("--username", required=True, help="owner; created if missing")
    channel.add_argument("--slug", required=True)
    channel.add_argument("--name", required=True)

    project = commands.add_parser("create-project", help="add a project to a channel")
    project.add_argument("--channel", required=True, help="channel slug")
    project.add_argument("--slug", required=True)
    project.add_argument("--name", required=True)
    project.add_argument("--description")
    project.add_argument("--url")
    project.add_argument("--repo-url")

    video = commands.add_parser("add-video", help="add a video by YouTube URL")
    video.add_argument("--channel", required=True, help="channel slug")
    video.add_argument("--url", required=True, help="YouTube URL")
    video.add_argument("--project", help="project slug")
    video.add_argument("--episode", type=int, help="episode number")
    video.add_argument(
        "--highlight", type=highlight_seconds, help="where the best moment starts, in seconds"
    )

    admin = commands.add_parser("set-admin", help="make a user an admin (or --revoke)")
    admin.add_argument("--username", required=True)
    admin.add_argument("--revoke", action="store_true", help="remove admin rights instead")

    return parser


async def run_command(session: AsyncSession, args: argparse.Namespace) -> str:
    """Call the matching service and return a one-line summary."""
    if args.command == "create-channel":
        channel = await create_channel(
            session, username=args.username, slug=args.slug, name=args.name
        )
        return f"Created channel '{channel.slug}' (id {channel.id})"

    if args.command == "create-project":
        project = await create_project(
            session,
            channel_slug=args.channel,
            slug=args.slug,
            name=args.name,
            description=args.description,
            url=args.url,
            repo_url=args.repo_url,
        )
        return f"Created project '{project.slug}' (id {project.id})"

    if args.command == "set-admin":
        user = await set_admin(session, args.username, is_admin=not args.revoke)
        return f"'{user.username}' is {'now' if user.is_admin else 'no longer'} an admin"

    video = await add_video(
        session,
        channel_slug=args.channel,
        url=args.url,
        project_slug=args.project,
        episode_number=args.episode,
        highlight_start_seconds=args.highlight,
    )
    return f"Added video '{video.title}' (id {video.id}, YouTube {video.youtube_id})"


async def main() -> int:
    args = build_parser().parse_args()
    try:
        async with SessionLocal() as session:
            try:
                message = await run_command(session, args)
                await session.commit()
            except ServiceError as error:
                # Expected problems (duplicate slug, bad URL) get a plain
                # message instead of a traceback. Leaving the session
                # uncommitted rolls the transaction back.
                print(f"Error: {error}", file=sys.stderr)
                return 1
        print(message)
        return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
