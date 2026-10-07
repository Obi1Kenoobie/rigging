import logging


# package logger: build messages show at INFO level by default.
# to silence them run: logging.getLogger('rigging').setLevel(logging.WARNING)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
