# src/auto_header/handlers/__init__.py
from ..core import FileHandler
from .bash import BashHandler
from .powershell import PowerShellHandler
from .python import PythonHandler
from .terraform import TerraformHandler
from .yaml import YAMLHandler

HANDLERS: list[type[FileHandler]] = [
    PythonHandler,
    PowerShellHandler,
    TerraformHandler,
    BashHandler,
    YAMLHandler,
]
