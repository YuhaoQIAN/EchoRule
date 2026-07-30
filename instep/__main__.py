"""Allow running as python -m instep.cli"""
from .cli import main
import sys

sys.exit(main())
