"""Fail-closed boundaries for destructive operations in disposable acceptance databases."""

from urllib.parse import urlsplit


def require_local_docker_host(environment):
    host = environment.get("DOCKER_HOST", "")
    if host and not host.startswith("unix://"):
        raise RuntimeError("A remote DOCKER_HOST is not permitted")


def require_owned_database(settings, inspect):
    address = urlsplit(settings["DATABASE_URL"])
    if (
        address.scheme != "postgresql"
        or address.hostname != "127.0.0.1"
        or address.path != "/zia_acceptance"
        or address.query
        or address.fragment
    ):
        raise RuntimeError("Refusing nonlocal or unexpected acceptance database")
    info = inspect(settings["ZIA_ACCEPTANCE_DB_ID"])
    if not info["State"]["Running"]:
        raise RuntimeError("Owned acceptance database is not running")
    if info["Config"]["Labels"]["zia.acceptance.run"] != settings["ZIA_ACCEPTANCE_RUN"]:
        raise RuntimeError("Database container is not owned by this run")
    bindings = info["NetworkSettings"]["Ports"]["5432/tcp"]
    if bindings != [{"HostIp": "127.0.0.1", "HostPort": str(address.port)}]:
        raise RuntimeError("Database address does not match the owned container")
