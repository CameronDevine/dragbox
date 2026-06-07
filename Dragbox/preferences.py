"""Preference storage for Dragbox."""

from __future__ import annotations

from configparser import ConfigParser
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from version import pref_id

_DEFAULTS = {
    "stick": True,
    "open": False,
    "remove": False,
}


class PreferenceStore:
	def __init__(self) -> None:
		self._path = Path.home() / ".config" / "dragbox" / "preferences.ini"
		self._values: Dict[str, bool] = {}
		self._callbacks: Dict[str, List[Tuple[Callable, object]]] = {}
		self._load()

	def _normalize_key(self, key: str) -> str:
		return key.removeprefix(pref_id) if key.startswith(pref_id) else key

	def _load(self) -> None:
		self._values.update(_DEFAULTS)
		if not self._path.exists():
			return

		parser = ConfigParser()
		parser.read(self._path)
		if not parser.has_section("preferences"):
			return

		for key, default in _DEFAULTS.items():
			if parser.has_option("preferences", key):
				self._values[key] = parser.getboolean("preferences", key)
			else:
				self._values[key] = default

	def _save(self) -> None:
		self._path.parent.mkdir(parents=True, exist_ok=True)
		parser = ConfigParser()
		parser.add_section("preferences")
		for key, value in sorted(self._values.items()):
			parser.set("preferences", key, "true" if value else "false")
		with self._path.open("w", encoding="utf-8") as handle:
			parser.write(handle)

	def get_bool(self, key: str, if_none: Optional[bool] = None) -> Optional[bool]:
		key = self._normalize_key(key)
		return self._values.get(key, if_none)

	def set_bool(self, key: str, value: bool) -> None:
		key = self._normalize_key(key)
		changed = self._values.get(key) != bool(value)
		self._values[key] = bool(value)
		self._save()
		if changed:
			for callback, user_info in self._callbacks.get(key, []):
				callback(self, None, key, user_info)

	def notify_add(self, key: str, callback, user_info=None) -> None:
		key = self._normalize_key(key)
		self._callbacks.setdefault(key, []).append((callback, user_info))


shared_client = PreferenceStore()


def get_gconf_client():
	"""Return the shared preference store."""
	return shared_client


def get_bool(key, if_none=None):
	return shared_client.get_bool(key, if_none=if_none)


def set_bool(key, value):
	shared_client.set_bool(key, value)


def notify_add(key, callback, user_info=None):
	shared_client.notify_add(key, callback, user_info)
