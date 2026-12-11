import sys

from loguru import logger as loguru_logger


class Logger:
    _configured = False

    def __init__(self):
        if not Logger._configured:
            loguru_logger.remove()
            loguru_logger.add(
                sys.stderr,
                format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
                level="INFO",
                diagnose=False,
                backtrace=False,
            )
            Logger._configured = True
        self._logger = loguru_logger

    def info(self, message: str, *args) -> None:
        self._logger.info(message, *args)

    def warning(self, message: str, *args) -> None:
        self._logger.warning(message, *args)

    def error(self, message: str, *args) -> None:
        self._logger.error(message, *args)


logger = Logger()
