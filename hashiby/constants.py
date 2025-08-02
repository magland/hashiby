"""
Constants and configuration for hashiby.
"""

# Default file patterns to ignore
DEFAULT_IGNORE_PATTERNS = [
    # Version control
    ".git",
    ".svn",
    ".hg",
    ".bzr",

    # Python
    "__pycache__",
    "*.pyc",
    "*.pyo",
    "*.pyd",
    ".Python",
    "build",
    "develop-eggs",
    "dist",
    "downloads",
    "eggs",
    ".eggs",
    "lib",
    "lib64",
    "parts",
    "sdist",
    "var",
    "wheels",
    "*.egg-info",
    ".installed.cfg",
    "*.egg",

    # Node.js
    "node_modules",
    "npm-debug.log*",
    "yarn-debug.log*",
    "yarn-error.log*",
    ".npm",
    ".yarn-integrity",

    # OS generated files
    ".DS_Store",
    ".DS_Store?",
    "._*",
    ".Spotlight-V100",
    ".Trashes",
    "ehthumbs.db",
    "Thumbs.db",
    "desktop.ini",

    # IDE and editor files
    ".vscode",
    ".idea",
    "*.swp",
    "*.swo",
    "*~",

    # Temporary files
    "*.tmp",
    "*.temp",
    "*.log",

    # Backup files
    "*.bak",
    "*.backup",

    # hashiby database files
    ".hashiby.json",
]

# Database filename
DATABASE_FILENAME = ".hashiby.json"

# Supported hash algorithm
HASH_ALGORITHM = "sha1"
