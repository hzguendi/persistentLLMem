"""
ANSI color codes and formatting utilities for terminal output.
"""

import sys

# ANSI color codes for terminal formatting
COLORS = {
    "RESET": "\033[0m",
    "BOLD": "\033[1m",
    "UNDERLINE": "\033[4m",
    "BLINK": "\033[5m",
    "REVERSE": "\033[7m",
    "DIM": "\033[2m",

    # Regular colors
    "BLACK": "\033[30m",
    "RED": "\033[31m",
    "GREEN": "\033[32m",
    "YELLOW": "\033[33m",
    "BLUE": "\033[34m",
    "MAGENTA": "\033[35m",
    "CYAN": "\033[36m",
    "WHITE": "\033[37m",

    # Bright colors
    "BRIGHT_BLACK": "\033[90m",
    "BRIGHT_RED": "\033[91m",
    "BRIGHT_GREEN": "\033[92m",
    "BRIGHT_YELLOW": "\033[93m",
    "BRIGHT_BLUE": "\033[94m",
    "BRIGHT_MAGENTA": "\033[95m",
    "BRIGHT_CYAN": "\033[96m",
    "BRIGHT_WHITE": "\033[97m",

    # Background colors
    "BG_BLACK": "\033[40m",
    "BG_RED": "\033[41m",
    "BG_GREEN": "\033[42m",
    "BG_YELLOW": "\033[43m",
    "BG_BLUE": "\033[44m",
    "BG_MAGENTA": "\033[45m",
    "BG_CYAN": "\033[46m",
    "BG_WHITE": "\033[47m",

    # Bright background colors
    "BG_BRIGHT_BLACK": "\033[100m",
    "BG_BRIGHT_RED": "\033[101m",
    "BG_BRIGHT_GREEN": "\033[102m",
    "BG_BRIGHT_YELLOW": "\033[103m",
    "BG_BRIGHT_BLUE": "\033[104m",
    "BG_BRIGHT_MAGENTA": "\033[105m",
    "BG_BRIGHT_CYAN": "\033[106m",
    "BG_BRIGHT_WHITE": "\033[107m",
}

# Log level colors
LOG_COLORS = {
    "DEBUG": COLORS["DIM"],
    "INFO": COLORS["GREEN"],
    "WARNING": COLORS["YELLOW"],
    "ERROR": COLORS["RED"],
    "CRITICAL": COLORS["BRIGHT_RED"] + COLORS["BOLD"],
}


def color_text(text: str, *color_codes: str) -> str:
    """Apply color codes to text and reset at the end."""
    if not sys.stdout.isatty():
        return text  # No colors if not a terminal
    colors = "".join(color_codes)
    return f"{colors}{text}{COLORS['RESET']}"


def bold(text: str) -> str:
    return color_text(text, COLORS["BOLD"])


def underline(text: str) -> str:
    return color_text(text, COLORS["UNDERLINE"])


def green(text: str) -> str:
    return color_text(text, COLORS["GREEN"])


def blue(text: str) -> str:
    return color_text(text, COLORS["BLUE"])


def cyan(text: str) -> str:
    return color_text(text, COLORS["CYAN"])


def yellow(text: str) -> str:
    return color_text(text, COLORS["YELLOW"])


def red(text: str) -> str:
    return color_text(text, COLORS["RED"])


def magenta(text: str) -> str:
    return color_text(text, COLORS["MAGENTA"])


def dim(text: str) -> str:
    return color_text(text, COLORS["DIM"])


def colored_log_level(level: str) -> str:
    """Return colored log level name."""
    color = LOG_COLORS.get(level, COLORS["RESET"])
    if not sys.stdout.isatty():
        return level
    return f"{color}{level}{COLORS['RESET']}"