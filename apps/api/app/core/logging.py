import logging
import sys


def configure_logging(level: str) -> None:
    """Format log sederhana satu baris. Fase 9 bisa diganti JSON untuk platform hosting."""
    logging.basicConfig(
        level=level,
        stream=sys.stdout,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        force=True,
    )
