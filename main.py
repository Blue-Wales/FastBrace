#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""FastBrace CLI entrypoint.

Manages the API server, domain event bus, scheduled cron jobs, and database operations.
"""

import os
import traceback

import click
from fastapi import applications
from loguru import logger

from entrance.api_server import start_api_server
from entrance.cron_job import start_cron_job
from entrance.event_bus import start_event_bus
from infrastructure.core.settings import app_settings
from infrastructure.utils.cache import init_cache
from infrastructure.utils.database import init_database
from infrastructure.utils.swagger_ui_patch import swagger_monkey_patch

# Apply local static Swagger UI monkey patch
applications.get_swagger_ui_html = swagger_monkey_patch


@click.group(invoke_without_command=True)
@click.option("--version", is_flag=True, help="Show version information")
@click.pass_context
def cli(ctx, version):
    """FastBrace CLI.

    Manage API server, event bus, scheduled jobs, and database migrations.
    """
    if version:
        click.echo(f"FastBrace {app_settings.service_version}")
        return

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.group()
def server():
    """Server management commands."""
    pass


@server.command()
@click.option(
    "--host",
    default="0.0.0.0",
    help="Bind host address",
    show_default=True,
)
@click.option(
    "--port",
    default=8000,
    type=int,
    help="Bind port number",
    show_default=True,
)
@click.option(
    "--debug/--no-debug",
    default=False,
    help="Enable debug mode",
    show_default=True,
)
@click.option(
    "--reload/--no-reload",
    default=False,
    help="Enable auto-reload on code changes",
    show_default=True,
)
@click.option(
    "--workers", default=1, type=int, help="Number of worker processes", show_default=True
)
@click.option(
    "--log-level",
    default="info",
    type=click.Choice(["critical", "error", "warning", "info", "debug", "trace"]),
    help="Log level",
    show_default=True,
)
@click.option(
    "--access-log/--no-access-log",
    default=True,
    help="Enable HTTP access logs",
    show_default=True,
)
def api(
    host: str,
    port: int,
    debug: bool,
    reload: bool,
    workers: int,
    log_level: str,
    access_log: bool,
):
    """Start the FastAPI HTTP server."""
    try:
        if debug:
            os.environ["LOG_DEBUG"] = "true"

        workers = 1 if reload else workers

        click.echo("Starting API server...")
        click.echo(f"Address: http://{host}:{port}")
        click.echo(f"Debug: {'ON' if debug else 'OFF'}")
        click.echo(
            f"Reload: {'ON' if reload else 'OFF'} (workers=1 when enabled)"
        )
        click.echo(f"Workers: {workers}")
        click.echo(f"Log Level: {log_level.upper()}")
        click.echo(f"Access Log: {'ON' if access_log else 'OFF'}")

        if debug:
            if not reload:
                reload = True
                click.echo("Auto-enabled reload in debug mode")
            if log_level != "debug":
                log_level = "debug"
                click.echo("Set log level to debug")

        start_api_server(host, port, reload, log_level, workers, access_log)
    except KeyboardInterrupt:
        click.echo("\nServer stopped")
    except Exception as e:
        logger.error(f"服务启动失败: {e}, traceback: {traceback.format_exc()}")
        click.echo(f"\nFailed to start server: {e}", err=True)
        exit(1)


@server.command()
@click.option("--debug", is_flag=True, help="Enable debug mode")
def events(debug: bool):
    """Start the cross-domain event bus worker."""
    try:
        if debug:
            os.environ["LOG_DEBUG"] = "true"

        click.echo("Starting event bus...")
        init_cache(app_settings.redis_db)
        start_event_bus()
    except Exception as e:
        error_msg = f"Command failed: {e}"
        logger.error(f"{error_msg}, traceback: {traceback.format_exc()}")
        click.echo(error_msg, err=True)
        exit(1)


@server.command(name="cron_jobs")
@click.option("--debug", is_flag=True, help="Enable debug mode")
def cron_jobs(debug: bool):
    """Start the Celery Beat cron scheduler."""
    try:
        if debug:
            os.environ["LOG_DEBUG"] = "true"
        click.echo("Starting cron scheduler...")
        start_cron_job()
    except Exception as e:
        error_msg = f"Command failed: {e}"
        logger.error(f"{error_msg}, traceback: {traceback.format_exc()}")
        click.echo(error_msg, err=True)
        exit(1)


@cli.group()
def db():
    """Database management commands."""
    pass


@db.command()
def migrate():
    """Run Alembic database migrations to head."""
    from scripts.init_database import run_migrations

    click.echo("Running Alembic migrations...")
    if not run_migrations():
        click.echo("Database migration failed", err=True)
        exit(1)
    click.echo("Database migration succeeded")


@db.command()
@click.option(
    "--force-recreate",
    is_flag=True,
    default=False,
    help="Force clear and rebuild permission resources",
)
def seed(force_recreate: bool):
    """Seed default super-admin and permission resources."""
    from scripts.init_database import init_admin_user
    from scripts.permission_init import PermissionResourceInitializer

    click.echo("Seeding admin account and permissions...")
    init_database(app_settings.db)
    if not init_admin_user():
        click.echo("Failed to seed admin user", err=True)
        exit(1)
    initializer = PermissionResourceInitializer()
    if not initializer.initialize_permissions(force_recreate=force_recreate):
        click.echo("Failed to seed permissions", err=True)
        exit(1)
    click.echo("Seed completed successfully")


if __name__ == "__main__":
    cli()
