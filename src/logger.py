import logging
import os
from logging.handlers import RotatingFileHandler

_configured = False

def get_logger(name: str) -> logging.Logger:
    global _configured
    if not _configured:
        root = logging.getLogger("analyst")
        root.setLevel(os.getenv("LOG_LEVEL", "INFO"))
        fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        console = logging.StreamHandler()
        console.setFormatter(fmt)
        root.addHandler(console)
        try:
            os.makedirs("logs", exist_ok=True)
            file_handler = RotatingFileHandler(
                "logs/app.log", maxBytes=1_000_000, backupCount=2, encoding="utf-8")
            file_handler.setFormatter(fmt)
            root.addHandler(file_handler)
        except OSError:
            pass 
        _configured = True
    return logging.getLogger(f"analyst.{name}")