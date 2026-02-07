# logging_setup.py
import os
import logging
from config import LOGS_DIR, LOG_LEVEL, LOG_FORMAT

def setup_logging():
    # logs/ ফোল্ডার না থাকলে বানাবে
    os.makedirs(LOGS_DIR, exist_ok=True)

    log_file = os.path.join(LOGS_DIR, "bot.log")

    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format=LOG_FORMAT,
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger("EXU_CODER")
    logger.info("✅ Logging system initialized")
    return logger