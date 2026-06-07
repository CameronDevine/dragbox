"""Data model for Dragbox."""

from __future__ import annotations

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")

from gi.repository import Gdk, Gio, GObject, Gtk

from shelfitem import (
	FILE_TYPE,
	TARGET_TYPE_TEXT,
	TARGET_TYPE_URI_LIST,
	TEXT_TYPE,
	make_item,
)
import preferences


class Store(object):
	"""Simple item store."""

	def __init__(self):
		self.items = []

	def __contains__(self, item):
		return item in self.items

	def __iter__(self):
		return iter(self.items)

	def __len__(self):
		return len(self.items)

	def append(self, item):
		self.items.append(item)

	def remove(self, item):
		self.items.remove(item)


class DataController(GObject.GObject):
	"""Manage shelf items and emit change signals."""

	__gtype_name__ = "DataController"
	__gsignals__ = {
		"item-added": (GObject.SignalFlags.RUN_LAST, None, (object,)),
		"item-removed": (GObject.SignalFlags.RUN_LAST, None, (object,)),
	}

	def __init__(self):
		super().__init__()
		self.store = Store()

	def handle_drop_data(self, info, selection_data):
		if info == TARGET_TYPE_TEXT:
			return self._get_text_from_selection(selection_data)
		if info == TARGET_TYPE_URI_LIST:
			return self._get_files_from_selection(selection_data)
		return False

	def _get_text_from_selection(self, selection_data):
		text = selection_data.get_text()
		if text:
			self._handle_new_item(text, TEXT_TYPE)
			return True
		return False

	def _get_files_from_selection(self, selection_data):
		files = selection_data.get_uris()
		for uri in files:
			gfile = Gio.File.new_for_uri(uri)
			data = gfile.get_path()
			data_type = FILE_TYPE
			if data is None:
				data = uri
				data_type = TEXT_TYPE
			self._handle_new_item(data, data_type)
		return True

	def _handle_new_item(self, data, type):
		item = make_item(data, type)
		self.store.append(item)
		self.emit("item-added", item)

	def add_item(self, data, type):
		self._handle_new_item(data, type)

	def remove_item(self, item):
		self.store.remove(item)
		self.emit("item-removed", item)

	def check_if_valid(self, item):
		if not item.is_valid() and item in self.store:
			self.remove_item(item)

	def get_items(self):
		return iter(self.store)

	def activate(self, item):
		if item.get_type() == FILE_TYPE:
			if preferences.get_bool("open", if_none=False):
				self._open_file(item)
				return
		self.put_on_clipboard(item)

	def _open_file(self, item):
		file_uri = item.get_uri()
		try:
			Gtk.show_uri_on_window(None, file_uri, 0)
		except Exception:
			from utils import print_error

			print_error("Could not open %s" % file_uri)

	def put_on_clipboard(self, item):
		clip = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)  # type: ignore[name-defined]
		owner = clip.get_owner()
		if owner is not None:
			return

		drag_targets = item.get_targets()
		done_ignored = lambda *x: None
		clip.set_with_data(drag_targets, self._clipboard_copy, done_ignored, user_data=item)
		clip.set_can_store(drag_targets)
		clip.store()

	def _clipboard_copy(self, clipboard, selection_data, target_type, item):
		if item:
			item.write_to_selection(selection_data, target_type)
		return True
