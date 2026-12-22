from sqlalchemy import text
from sqlalchemy.engine import make_url

DEVELOPMENT = "br-late-glitter-bipk0zlm"
TEST = "br-cool-rice-bia2v63f"
PRODUCTION = "br-twilight-dawn-biqdjmu5"


def check_endpoints(dev: str, test: str) -> None:
    def endpoint(url):
        host = make_url(url).host
        if not host or not host.lower().endswith(".neon.tech"):
            raise RuntimeError("Expected a Neon endpoint")
        return host.lower().split(".")[0].removesuffix("-pooler")

    if dev == test or endpoint(dev) == endpoint(test):
        raise RuntimeError("Test endpoint overlaps development")


def verify_branch(connection, expected: str) -> None:
    actual = connection.scalar(text("SELECT current_setting('neon.branch_id', true)"))
    if actual != expected:
        raise RuntimeError("Neon branch verification failed")
