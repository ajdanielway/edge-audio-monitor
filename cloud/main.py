"""Cloud Analysis Server — main entry point."""

from __future__ import annotations

import logging

import uvicorn

from cloud.server import create_cloud_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)


def main():
    app = create_cloud_app()
    uvicorn.run(app, host="0.0.0.0", port=8081, log_level="info")


if __name__ == "__main__":
    main()
