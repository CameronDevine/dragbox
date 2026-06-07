"""Main Dragbox window."""

from __future__ import annotations

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")

from gi.repository import Gdk, GLib, Gtk

import preferences
from utils import print_debug, print_error


class ItemView(object):
	"""Widget wrapper for a single drag item."""

	def __init__(self, item):
		self._signals = {
			"activate": [],
			"clicked": [],
			"close": [],
			"dragged": [],
		}

		self.button = Gtk.Button(label="Placeholder Button")
		self.button.set_relief(Gtk.ReliefStyle.NONE)
		label = self.button.get_child()
		if label is not None:
			label.set_justify(Gtk.Justification.LEFT)
			label.set_xalign(0.0)

		hbox = Gtk.HBox(False, 0)
		hbox.pack_start(self.button, True, True, 0)

		closebtn = Gtk.Button()
		image = Gtk.Image.new_from_icon_name("window-close", Gtk.IconSize.MENU)
		closebtn.set_image(image)
		closebtn.set_relief(Gtk.ReliefStyle.NONE)
		closebtn.connect("clicked", self._cb_close_button, hbox)
		closebtn.set_can_focus(False)
		closebtn.set_size_request(22, 22)

		alignment = Gtk.Alignment()
		alignment.set(1, 0, 0, 0)
		alignment.add(closebtn)
		hbox.pack_start(alignment, False, False, 0)

		event_box = Gtk.EventBox()
		event_box.add(hbox)

		self.__child = event_box
		self.__child.show_all()

		self.set_item(item)
		self.setup_signals()
		self.set_as_drag_source()

		self.button.set_tooltip_text(self.item.get_description())

	def connect(self, signal_name, callback):
		self._signals[signal_name].append(callback)

	def _emit(self, signal_name, *args):
		for callback in self._signals[signal_name]:
			callback(self, *args)

	def setup_signals(self):
		self.button.connect("clicked", self._cb_activate)
		self.button.connect("button-press-event", self._cb_other_click)

	def set_as_drag_source(self):
		self.button.drag_source_set(
			Gdk.ModifierType.BUTTON1_MASK,
			self.item.get_targets(),
			Gdk.DragAction.DEFAULT | Gdk.DragAction.COPY | Gdk.DragAction.MOVE | Gdk.DragAction.LINK,
		)
		self.button.connect("drag-data-get", self._cb_drag_send)
		self.button.connect("drag-end", self._cb_drag_end)

	def _cb_close_button(self, widget, event):
		self._emit("close", self.item)

	def _cb_activate(self, widget):
		self._emit("activate", self.item)

	def _cb_other_click(self, widget, event):
		self._emit("clicked", self.item, event)

	def _cb_drag_end(self, widget, context):
		success = bool(context.get_dest_window())
		self._emit("dragged", self.item, success)

	def _cb_drag_send(self, widget, context, selection, target_type, event_time):
		self.item.write_to_selection(selection, target_type)
		return True

	def get_widget(self):
		return self.__child

	def get_item(self):
		return self.item

	def set_item(self, obj):
		self.item = obj

		def ellipsize(s, width, mark=".."):
			if len(s) < width:
				return s
			mark_len = len(mark)
			tail = (width - mark_len) // 2
			return u"".join((s[: width - tail - mark_len], mark, s[-tail:]))

		icon = self.item.get_icon()
		name = self.item.get_name()
		if icon:
			icon_widget = Gtk.Image()
			icon_widget.set_from_pixbuf(icon)
			self.button.set_image(icon_widget)
			self.button.set_always_show_image(True)
			line_length = 35
			name = name.replace("_", "__")
		else:
			line_length = 45

		lines = name.split("\n")
		name = u"\n".join(ellipsize(line, line_length) for line in lines)
		self.button.set_label(name)
		self.button.set_alignment(0, 0.5)


class WindowController(object):
	"""Main window controller."""

	def __init__(self, controller, window_title):
		self.item_views = {}
		self.item_control = controller
		self.placeholder = None
		self.create_window(window_title)

		preferences.notify_add("stick", self.cb_stick_pref_changed)
		controller.connect("item-added", self.added_item)
		controller.connect("item-removed", self.removed_item)

	def show_window(self):
		self.window.show_all()
		self.window.deiconify()
		self.window.present()

	def ready_window(self):
		self.window.show_all()
		self.adjust_window_size()
		stick = preferences.get_bool("stick", if_none=True)
		if stick:
			self.window.stick()
		self.full_refresh()

	def quit_all(self, ignored=None):
		from utils import quit_dragbox

		quit_dragbox()

	def create_window(self, name=None):
		self.window = Gtk.Window()
		window_display = self.window.get_display()
		print_debug("Window display is %s" % window_display)
		if not window_display:
			from utils import quit_dragbox

			print_error("Could not get X Display")
			quit_dragbox()

		if name:
			self.window.set_title(name)

		self.window.connect("destroy", self.quit_all)
		self.window.connect("button-press-event", self.cb_window_click)

		self.vbox = Gtk.VBox(False, 0)

		scrollbox = Gtk.ScrolledWindow()
		scrollbox.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
		scrollbox.set_border_width(0)
		self.window.add(scrollbox)
		scrollbox.add_with_viewport(self.vbox)

		self.make_placeholder()
		try:
			self.window.set_icon_name("edit-paste")
		except Exception:
			pass

		from shelfitem import file_targets, text_targets

		self.window.drag_dest_set(
			Gtk.DestDefaults.ALL,
			file_targets + text_targets,
			Gdk.DragAction.DEFAULT | Gdk.DragAction.COPY,
		)
		self.window.connect("drag-data-received", self.cb_drag_data_received)

	def adjust_window_size(self, shrink=False):
		minwidth = 200
		minheight = 200
		maxheight = 500

		win = self.window
		win.show_all()
		scrollbox = self.window.get_child()
		widget = scrollbox.get_child()
		oldw, oldh = win.get_size()
		req = widget.size_request()
		w, h = req.width, req.height

		if not self.item_views and not self.placeholder:
			self.make_placeholder()
			return

		w = max(minwidth, w)
		h = max(minheight, h)
		h = min(maxheight, h)

		w = max(w, oldw)

		if not shrink:
			vadj = scrollbox.get_vadjustment()
			page_size = vadj.get_page_size()
			if h > page_size:
				vadj.set_value(vadj.get_upper() - page_size)
				widget.queue_draw()

		if h < oldh:
			h = oldh

		win.resize(w, h)

	def make_placeholder(self):
		self.placeholder = Gtk.Label(label="Drag files and text here")
		self.placeholder.set_sensitive(False)
		self.placeholder.show()
		self.vbox.add(self.placeholder)

	def added_item(self, ctrl, item):
		self.add_dragitem(item)

	def removed_item(self, ctrl, item):
		child = self.item_views.pop(item, None)
		if child is not None:
			self._remove_child(child.get_widget())

	def _remove_child(self, child, resize=True):
		self.vbox.remove(child)
		if resize:
			self.adjust_window_size(shrink=True)

	def full_refresh(self):
		for view in list(self.item_views.values()):
			self._remove_child(view.get_widget(), resize=False)
		self.item_views.clear()
		for item in self.item_control.get_items():
			self.add_dragitem(item, lazily=True)
		GLib.timeout_add(50, self.adjust_window_size)

	def add_dragitem(self, item, lazily=False):
		if self.placeholder:
			self.vbox.remove(self.placeholder)
			self.placeholder = None

		handle = ItemView(item)
		self.vbox.pack_start(handle.get_widget(), False, True, 0)
		self.item_views[item] = handle
		self._add_dragitem_callbacks(handle)

		if not lazily:
			GLib.timeout_add(50, self.adjust_window_size)

	def _add_dragitem_callbacks(self, handle):
		handle.connect("activate", self.cb_dragitem_click)
		handle.connect("clicked", self.cb_dragitem_other_click)
		handle.connect("dragged", self.cb_dragitem_dragged)
		handle.connect("close", self.cb_close_button)

	def cb_drag_data_received(self, widget, drag_context, x, y, selection_data, info, timestamp):
		source_widget = drag_context.get_source_widget()
		if source_widget:
			return False

		if not self.item_control.handle_drop_data(info, selection_data):
			print_error("Drop data not handled")
			drag_context.finish(False, False, timestamp)
			return False
		drag_context.finish(True, False, timestamp)
		return True

	def cb_dragitem_dragged(self, widget, item, success):
		if not success:
			return

		if preferences.get_bool("remove", False):
			self.item_control.remove_item(item)
			return

		def check_valid(_wid, _item):
			self.item_control.check_if_valid(item)
			return False

		GLib.timeout_add(100, check_valid, widget, item)
		GLib.timeout_add(3000, check_valid, widget, item)

	def cb_close_button(self, widget, item):
		self.item_control.remove_item(item)

	def cb_dragitem_click(self, widget, item):
		self.item_control.activate(item)

	def cb_dragitem_other_click(self, widget, item, event):
		if event.button == 3:
			return self._popup_menu(widget, event, item)
		return False

	def cb_window_click(self, widget, event, user_info=None):
		if event.button == 2:
			return self._handle_move_drag(event)
		if event.button == 3:
			return self._popup_menu(widget, event)
		return False

	def _popup_menu(self, widget, event, item=None):
		def prefs(item):
			import preferences_controller

			preferences_controller.shared.show_window()

		def copy_item(item):
			self.item_control.put_on_clipboard(item)

		def remove_item(item):
			self.item_control.remove_item(item)

		def cut_item(item):
			copy_item(item)
			remove_item(item)

		from aboutdialog import show_about_dialog

		std = [
			("Preferences", prefs),
			("About", show_about_dialog),
			("Quit", self.quit_all),
		]
		edit_items = [
			("Copy", copy_item),
			("Cut", cut_item),
			("Delete", remove_item),
			(None, None),
		]
		menu_items = edit_items + std if item else std
		menu = _make_menu(menu_items, item)

		widget.grab_focus()
		menu.popup(None, None, None, event.button, event.time)
		return True

	def _handle_move_drag(self, event):
		x, y = event.get_root_coords()
		self.window.begin_move_drag(event.button, int(x), int(y), event.time)
		return True

	def cb_stick_pref_changed(self, client, connection, entry, user_info):
		print_debug("In window sticky callback")
		if client.get_bool(entry, if_none=True):
			self.window.stick()
		else:
			self.window.unstick()


def _make_menu(items, user_info):
	cmenu = Gtk.Menu()
	for (name, callback) in items:
		if name is None:
			menu_item = Gtk.SeparatorMenuItem()
		else:
			menu_item = Gtk.MenuItem(label=name)
			if callback:
				menu_item.connect("activate", lambda _item, cb=callback, info=user_info: cb(info))
		cmenu.append(menu_item)
	cmenu.show_all()
	return cmenu
