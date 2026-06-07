"""Preferences window controller."""

from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")

from gi.repository import GdkPixbuf, Gtk

import preferences
from utils import print_debug


class preferences_controller(object):
	"""Control the preferences window."""

	def __init__(self):
		self.win = Gtk.Window(title="Dragbox Preferences")
		self.win.set_position(Gtk.WindowPosition.CENTER)
		self.win.set_border_width(7)
		self.win.connect("delete-event", self.cb_delete_event)

		main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
		self.win.add(main_box)

		grid = Gtk.Grid(column_spacing=12, row_spacing=6)
		main_box.pack_start(grid, False, False, 0)

		items_label = Gtk.Label()
		items_label.set_markup("<b>Items:</b>")
		items_label.set_xalign(0)
		grid.attach(items_label, 0, 0, 1, 1)

		window_label = Gtk.Label()
		window_label.set_markup("<b>Window:</b>")
		window_label.set_xalign(0)
		grid.attach(window_label, 0, 1, 1, 1)

		item_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
		grid.attach(item_box, 1, 0, 1, 1)

		self.check_open = Gtk.CheckButton(label="Click opens file")
		self.check_open.set_tooltip_text(
			"Open files by clicking them. The default for files and text snippets is otherwise to copy to clipboard."
		)
		self.check_open.connect("toggled", self.cb_open_toggled)
		item_box.pack_start(self.check_open, False, False, 0)

		self.check_remove = Gtk.CheckButton(label="Remove item after drag")
		self.check_remove.set_tooltip_text(
			"Remove an item from dragbox when it is successfully dragged"
		)
		self.check_remove.connect("toggled", self.cb_remove_toggled)
		item_box.pack_start(self.check_remove, False, False, 0)

		window_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
		grid.attach(window_box, 1, 1, 1, 1)

		self.check_stick = Gtk.CheckButton(label="Stick to all workspaces")
		self.check_stick.set_tooltip_text(
			"Stick the window to all workspaces (requires restart)"
		)
		self.check_stick.connect("toggled", self.cb_stick_toggled)
		window_box.pack_start(self.check_stick, False, False, 0)

		footer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
		main_box.pack_start(footer, True, True, 0)

		button_box = Gtk.ButtonBox()
		button_box.set_layout(Gtk.ButtonBoxStyle.END)
		button_box.set_spacing(5)
		footer.pack_start(button_box, False, False, 0)

		close_button = Gtk.Button.new_with_label("Close")
		close_button.connect("clicked", self.cb_close_clicked)
		button_box.add(close_button)

		stick = preferences.get_bool("stick", if_none=True)
		self.check_stick.set_active(stick)

		open_ = preferences.get_bool("open", if_none=False)
		self.check_open.set_active(open_)

		remove = preferences.get_bool("remove", if_none=False)
		self.check_remove.set_active(remove)

		try:
			self.win.set_icon_name("edit-paste")
		except Exception:
			pass

		self.win.hide()

	def show_window(self):
		if not self.win:
			return
		self.win.show_all()
		self.win.present()

	def close_window(self):
		self.win.hide()

	def cb_delete_event(self, *args):
		self.close_window()
		return True

	def cb_close_clicked(self, widget):
		self.close_window()

	def cb_stick_toggled(self, widget):
		preferences.set_bool("stick", widget.get_active())

	def cb_open_toggled(self, widget):
		preferences.set_bool("open", widget.get_active())

	def cb_remove_toggled(self, widget):
		preferences.set_bool("remove", widget.get_active())


shared = preferences_controller()
