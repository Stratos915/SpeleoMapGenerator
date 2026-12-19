"""One authoritative plugin version, shared by the GUI and PDF title blocks."""
from configparser import ConfigParser
from pathlib import Path

_metadata = ConfigParser(interpolation=None)
_metadata.read(Path(__file__).with_name("metadata.txt"), encoding="utf-8")
VERSION = _metadata["general"]["version"]
