"""Dragbox item types."""

from __future__ import annotations

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")

from gi.repository import Gdk, Gio, Gtk

FILE_TYPE = "file"
TEXT_TYPE = "text"
DATA_TYPE = "data"

TARGET_TYPE_TEXT = 80
TARGET_TYPE_URI_LIST = 81


def _target_entries():
	return {
		"text": [
			Gtk.TargetEntry.new("UTF8_STRING", 0, TARGET_TYPE_TEXT),
			Gtk.TargetEntry.new("TEXT", 0, TARGET_TYPE_TEXT),
			Gtk.TargetEntry.new("STRING", 0, TARGET_TYPE_TEXT),
			Gtk.TargetEntry.new("text/plain", 0, TARGET_TYPE_TEXT),
		],
		"file": [
			Gtk.TargetEntry.new("text/uri-list", 0, TARGET_TYPE_URI_LIST),
		],
	}


_TARGETS = _target_entries()
text_targets = _TARGETS["text"]
file_targets = _TARGETS["file"]


def make_item(obj, type):
	if type == FILE_TYPE:
		return FileItem(obj)
	return TextItem(obj)


class Item(object):
	maxtiplen = 512

	def __init__(self, obj, type):
		self.object = obj
		self.type = type

	def get_type(self):
		return self.type

	def get_object(self):
		return self.object

	def get_description(self):
		tip = self.object
		if len(tip) > self.maxtiplen:
			message = "\nContinued: %.1f KiB text total" % (len(tip) / 1024.0)
			tip = tip[: self.maxtiplen] + "  [...]" + message
		return tip

	def get_name(self):
		pass

	def write_to_selection(self, selection, target_type):
		if target_type == TARGET_TYPE_TEXT:
			selection.set_text(self.object, -1)
		else:
			from utils import print_error

			print_error("error with drag types?")

	def get_icon(self):
		return None

	def is_valid(self):
		return True

	def get_human_readable(self):
		return str(self.object)

	def _print_self(self, text, stream, null_terminate):
		end = "\0" if null_terminate else "\n"
		stream.write(text + end)


class TextItem(Item):
	def __init__(self, obj):
		super().__init__(obj, TEXT_TYPE)

	def get_name(self):
		lines = self.object.strip().split("\n", 3)
		return '"' + "\n".join(lines[:3]) + '"'

	def get_targets(self):
		return text_targets

	def print_to(self, stream, print_path=False, null_terminate=False):
		self._print_self(self.object, stream, null_terminate)


class FileItem(Item):
	def __init__(self, obj):
		super().__init__(obj, FILE_TYPE)

	def get_name(self):
		from os.path import split

		(pa, item) = split(self.object)
		if not item:
			item = pa
		return item

	def get_icon(self):
		from utils import get_icon_for_uri

		return get_icon_for_uri(self.get_uri(), icon_size=48)

	def get_targets(self):
		return text_targets + file_targets

	def write_to_selection(self, selection, target_type):
		if target_type == TARGET_TYPE_URI_LIST:
			selection.set_uris([self.get_uri()])
		else:
			super().write_to_selection(selection, target_type)

	def print_to(self, stream, print_path=False, null_terminate=False):
		text = self.object if print_path else self.get_uri()
		self._print_self(text, stream, null_terminate)

	def get_uri(self):
		return Gio.File.new_for_path(self.object).get_uri()

	def is_valid(self):
		return Gio.File.new_for_path(self.object).query_exists(None)
