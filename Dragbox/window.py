# Copyright (C) 2006 Ulrik Sverdrup
#
#   dragbox -- Commandline drag-and-drop tool for GNOME
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA  02110-1301
# USA 

import pygtk
pygtk.require('2.0')
import gtk
import gobject

from dragitem import TEXT_TYPE, FILE_TYPE, TARGET_TYPE_TEXT, TARGET_TYPE_URI_LIST
import dragitem
import preferences
from utils import print_error, print_debug

class Store (object):
	"""
	Data model for the collection of drag items
	"""
	def __init__(self):
		self.items = []

	def __contains__(self, item):
		return (item in self.items)
	
	def __iter__(self):
		return iter(self.items)
	
	def __len__(self):
		return len(self.items)

	def append(self, item):
		self.items.append(item)
	
	def remove(self, item):
		self.items.remove(item)

class DataController (gobject.GObject):
	"""
	Signals:
	item-added: parameters: added Item
	item-removed: parameters: removed Item
	full-refresh: all of store should be reloaded. no parameters
	"""
	__gtype_name__ = "DataController"
	def __init__(self, cli_flags):
		super(DataController, self).__init__()
		self.cli_flags = cli_flags
		self.store = Store()
	
	def setup_listener(self, listener):
		"""
		Setup `listener` to be called when data changes

		This is the recommended way to connect to DataController.
		full_refresh will be called.

		Methods:
		added_item(controller, item)
		removed_item(controller, item)
		full_refresh(controller)
		"""
		self.connect("item-added", listener.added_item)
		self.connect("item-removed", listener.removed_item)
		self.connect("full-refresh", listener.full_refresh)
		if self.store:
			listener.full_refresh()
	
	def handle_drop_data(self, info, selection_data):
		"""
		Handle incoming drop data
		
		return True if data was handled
		"""
		if info == TARGET_TYPE_TEXT:
			return self._get_text_from_selection(selection_data)
		elif info == TARGET_TYPE_URI_LIST: 
			return self._get_files_from_selection(selection_data)
		return False

	def _get_text_from_selection(self, selection_data):
		""" 
		internal method to handle dropped text 
		
		@param selection_data: Contains the dropped data 
		@type selection_data: a gtk.SelectionData object.  
		""" 
		text = selection_data.get_text()
		if text:
			self._handle_new_item(text, TEXT_TYPE)
			return True

	def _get_files_from_selection(self, selection_data):
		""" 
		internal method to handle dropped files 
		
		@param selection_data: Contains the dropped data 
		@type selection_data: a gtk.SelectionData object.  
		""" 
		files = selection_data.get_uris()
		from gnomevfs import get_local_path_from_uri
		
		for f in files:
			try:
				data = get_local_path_from_uri(f)
				type = FILE_TYPE
			except:
				data = f
				type = TEXT_TYPE	
			if data:
				self._handle_new_item(data, type)
		return True

	def _handle_new_item(self, data, type):
		"""
		Add a new item to the store

		Print it to stdout if needed
		"""
		item = dragitem.make_item(data, type)
		quiet = self.cli_flags.get("quiet", True)
		paths = self.cli_flags.get("paths", True)
		null = self.cli_flags.get("null", False)
		if not quiet:
			item.print_to_stdout(print_path=paths, null_terminate=null)
		self.store.append(item)
		self.emit("item-added", item)
	
	def add_item(self, data, type):
		self._handle_new_item(data, type)
	
	def remove_item(self, item):
		self.store.remove(item)
		self.emit("item-removed", item)
	
	def check_if_valid(self, item):
		"""
		Check if item is valid or remove
		"""
		if not item.is_valid() and item in self.store:
			self.remove_item(item)
	
	def get_items(self):
		return iter(self.store)

gobject.type_register(DataController)
gobject.signal_new("item-added", DataController, gobject.SIGNAL_RUN_LAST,
		gobject.TYPE_BOOLEAN, (gobject.TYPE_PYOBJECT, ))
gobject.signal_new("item-removed", DataController, gobject.SIGNAL_RUN_LAST,
		gobject.TYPE_BOOLEAN, (gobject.TYPE_PYOBJECT, ))
gobject.signal_new("full-refresh", DataController, gobject.SIGNAL_RUN_LAST,
		gobject.TYPE_BOOLEAN, ())


class window_controller(object):
	"""
	Dragbox' window controller object
	Keeps track of a window, a list of dragitem
	
	Handles drag-and-drop and copy and paste
	Handles pop-up menus
	"""
	def __init__(self, controller, cli_flags):
		""" 
		@param cli_flags: CLI options 
		@type cli_flags: a dictionary object.   
		""" 
		self.item_views = {}
		self.item_control = controller
		self.cli_flags = cli_flags
		self.placeholder = None
		
		title = self.cli_flags.get("window-title", "Dragbox")
		self.create_window(title)
		
		preferences.notify_add("stick", self.cb_stick_pref_changed)
		controller.setup_listener(self)
	
	def show_window(self):
		"""
		Moves the window to front
		""" 
		self.window.deiconify()
		self.window.present()
		self.window.window.focus()
		
	def run_window(self): 
		""" 
		Shows the controlled window,
		sets window properties and starts the
		GTK main loop
		 
		""" 
        # show it all
		self.window.show_all()
		self.adjust_window_size()		
		# Check the sticky preference
		stick = preferences.get_bool("stick", if_none=True)
		if stick: 
			self.window.stick()		
		
		gtk.main()
		
	def win_delete_event(self, event, more):
		""" 
		window close callback 
		""" 
		return False
	
	def win_destroy(self, event): 
		""" 
		terminate the main loop on window destroy event
		""" 
		from utils import quit_dragbox 
		quit_dragbox()
	
	def create_window(self, name=None):
		"""
		create a new window 
		"""
		self.window = gtk.Window(gtk.WINDOW_TOPLEVEL)
		if name:
			self.window.set_title(name)
    
		self.window.connect("delete_event", self.win_delete_event)
		self.window.connect("destroy", self.win_destroy)
		self.window.connect("button-press-event", self.cb_window_click)

		self.vbox = gtk.VBox(False, 0)

		# Add a scrollbox around the vbox
		# scrolls the list when it's too long
		scrollbox = gtk.ScrolledWindow()
		scrollbox.set_policy(gtk.POLICY_NEVER, gtk.POLICY_AUTOMATIC)
		scrollbox.set_border_width(0)
		self.window.add(scrollbox)
		scrollbox.add_with_viewport(self.vbox)
		
		# Add placeholder for newbies
		self.make_placeholder() 
		
		pixbuf = self.window.render_icon(gtk.STOCK_DND_MULTIPLE, gtk.ICON_SIZE_DIALOG)
		self.window.set_icon(pixbuf)
		
		# Setup window as a drag TARGET
		from dragitem import file_targets, text_targets
		self.window.drag_dest_set(gtk.DEST_DEFAULT_ALL, file_targets+text_targets, gtk.gdk.ACTION_DEFAULT | gtk.gdk.ACTION_COPY )
		self.window.connect("drag-data-received", self.cb_drag_data_received)
	
	def adjust_window_size(self, shrink=False):
		""" 
		Changes the window size to better fit the content 
		
		@param shrink: If the window is allowed to shrink horizontally 
		@type shrink: a bool object.  
		""" 
		#Resize window horizontally
		minwidth = 200
		minheight = 200
		maxheight = 500
		
		win = self.window
		widget = self.vbox.get_parent() #The viewport in the scrollbox
		scrollbox = self.window.get_child()
		(oldw, oldh) = win.get_size()
		(w, h) = widget.size_request()
		
		if w < 10:
			# Empty
			self.make_placeholder()
			return  
		
		w = max(minwidth, w)
		h = max(minheight, h)
		h = min(maxheight, h)
		
		w = max(w, oldw)
		
		if not shrink:
			vadj = scrollbox.get_vadjustment()
			if h > vadj.page_size:
				vadj.value = vadj.upper - vadj.page_size
				scrollbox.set_vadjustment(vadj)
				widget.queue_draw()
		
		#if not shrink:
		if h < oldh: h = oldh

		# keep old width
		win.resize(w,h)
	
	def make_placeholder(self): 
		self.placeholder = gtk.Label("Drag files and text here")
		self.placeholder.set_sensitive(False) 
		self.placeholder.show() 
		self.vbox.add(self.placeholder)
	
	def added_item(self, ctrl, item):
		self.add_dragitem(item)
	
	def removed_item(self, ctrl, item):
		"""
		Handle dragitem removal
		"""
		child = self.item_views.pop(item)
		self._remove_child(child)

	def _remove_child(self, child):
		""" 
		Removes a child of the main container widget
		@param child: the hbox child to be removed 
		@type child: a widget object.   
		 
		""" 
		self.vbox.remove(child)
		self.adjust_window_size(True)
	
	def full_refresh(self):
		print "Full refresh (not implemented)"
		for item in self.item_control.get_items():
			self.add_dragitem(item, lazily=True)
		gobject.timeout_add(50, self.adjust_window_size)
		 
	def add_dragitem(self, item, lazily=False):
		""" 
		Adds a dragitem's widget to the window's main container

		@param dragitem: Dragitem to be added 
		@type dragitem: a dragitem object.   
		lazily: if True, don't refresh after adding
		""" 
		# Remove placeholder if there
		if self.placeholder:
			self.vbox.remove(self.placeholder)
			self.placeholder = None 
				
		handle = dragitem.ItemView(item)	
		# Add the dragitem & close package to main container
		self.vbox.pack_start(handle, False, True, 0)
		
		handle.show()
		self.item_views[item] = handle
		self._add_dragitem_callbacks(handle)
		
		self.window.show_all()
		if not lazily:
			from gobject import timeout_add 
			timeout_add(50, self.adjust_window_size)
	
	def _add_dragitem_callbacks(self, handle):
		""" 
		Adds callbacks for individual dragitems
		""" 
		handle.connect("activate", self.cb_dragitem_click)
		handle.connect("clicked", self.cb_dragitem_other_click)
		handle.connect("dragged", self.cb_dragitem_dragged)
		handle.connect("close", self.cb_close_button)
		
	def cb_drag_data_received(self, widget, drag_context, x, y, selection_data, info, timestamp):
		""" 
		Callback when something is dropped on the window 
		""" 
		source_widget = drag_context.get_source_widget()
		if source_widget:
			# this is an internal drag, do not handle
			return False
			
		if not self.data_controller.handle_drop_data(info, selection_data):
			print_error("Drop data not handled")
			return
		drag_context.finish(True, False, timestamp)  #Finished w succ

	def cb_dragitem_dragged(self, widget, item, success):
		""" 
		Callback when drags end 
		""" 
		if not success:	
			return
		# Successful drag
		# check if we should remove anyways
		remove = preferences.get_bool("remove", False)
		if remove:
			self._remove_dragitem(widget, item)
			return
		
		# Remove if it's a move action and it moved
		# We have to wait for the filesystem to react
		# Make one quick and one slow to catch it all!
		if item.get_type() == FILE_TYPE:
			from gobject import timeout_add
			# Wait 0.1s and 3.0s
			timeout_add(100, self._remove_dragitem_if_gone, widget, item)
			timeout_add(3000, self._remove_dragitem_if_gone, widget, item)

	def cb_close_button(self, widget, item): 
		""" 
		Called when a drag item's close button is activated
		""" 
		self._remove_dragitem(item)

	def cb_dragitem_click(self, widget, item): 
		""" 
		Callback from button click 
		copies to clipboard or opens file
		"""  
		if item.get_type() == FILE_TYPE:
			open = preferences.get_bool("open", if_none=False)
			if open:
				self._open_file(item)
				return
		self._copy_to_clipboard(item)

	def _copy_to_clipboard(self, item): 
		""" 
		copies the represented object of arg to
		clipboard 
		""" 
		clip = gtk.clipboard_get() # get default clipboard
		owner = clip.get_owner() 
		if owner is not None:
			return 
		
		drag_targets = item.get_targets()
		clip.set_with_data(drag_targets, self.cb_clipboard_copy, self.cb_clipboard_done, user_data=item) 
		clip.set_can_store(drag_targets)
		clip.store() # force immediate retrieval?

	def _open_file(self, item): 
		""" 
		opens the file of the dragitem argument 
		""" 
		from gnome import url_show 
		file_uri = item.get_uri()
		try:
			url_show(file_uri)
		except:
			from utils import print_error
			print_error("Could not open %s" % file_uri) 
			
	def cb_clipboard_copy(self, clipboard, selectiondata, target_type, user_data=None):
		""" 
		callback called when clipboard copy data is retrieved 
		""" 
		
		dragitem = user_data
		if dragitem:
			dragitem.write_to_selection(selectiondata, target_type)
		 
		return True

	def cb_clipboard_done(self, clipboard, user_data=None):
		""" 
		callback when clipboard is relaxed

		currently does nothing 
		""" 
		pass
		
	def cb_dragitem_other_click(self, widget, item, event):
		""" 
		callback when the mouse button is clicked on the window
		handles mouse buttons 2 and 3 
		""" 
		if event.button is 3:
			# Right click
			menu = make_menu(self, item)
			widget.grab_focus()
			menu.popup(None,None,None, event.button, event.time)
			return True
		# Propagate event
		return False

	def cb_window_click(self, widget, event, user_info=None): 
		""" 
		Callback from button click in window
		handles popup menu  
		""" 
		if event.button is 3:
			# Right click
			menu = make_window_menu(self, None)
			menu.popup(None,None,None, event.button, event.time)
			return True
		if event.button is 2:
			(x,y) = event.get_root_coords()
			self.window.begin_move_drag(event.button, int(x), int(y), event.time)
			return True
		return False

	def cb_menu_copy(self, item): 
		self._copy_to_clipboard(item)

	def cb_menu_cut(self, item): 
		self._copy_to_clipboard(item)
		self._remove_dragitem(item)

	def cb_menu_remove(self, item): 
		self._remove_dragitem(item)

	def cb_menu_preferences(self, item): 
		import preferences_controller
		preferences_controller.shared.show_window()

	def cb_menu_quit(self, item):
		from utils import quit_dragbox 
		quit_dragbox()

	def _remove_dragitem_if_gone(self, item): 
		exists = item.is_valid()
		if not exists:
			self._remove_dragitem(item)
		return False
				 	 
	def _remove_dragitem(self, item): 
		""" 
		Finds the child box of the window that
		contains the dragitem and removes it 
		""" 
		self.item_control.remove_item(item)
	
	def cb_stick_pref_changed(client, connection, entry, user_info):
		""" 
		Callback from stick preference change
		
		@param client: gconf_client 
		@type client: an object. 
		
		@param connection:   
		@type connection: an object.  
		
		@param entry: The gconf entry 
		@type entry: a string object.    
		""" 
		from utils import print_debug
		print_debug("In window sticky callback") 
		self.window.set_sticky(client.get_bool(entry))

def make_menu(delegate, user_info):
	""" 
	Makes a context menu for a dragitem
	
	@param delegate: The object to receive menu callbacks 
	@type delegate: an object. 
	
	@param user_info: Passed as user_info with the callbacks
	@type user_info: an object.    
	""" 
	

	# menu items.
	items = [
		(gtk.STOCK_COPY, delegate.cb_menu_copy),
		(gtk.STOCK_CUT, delegate.cb_menu_cut),
		(gtk.STOCK_DELETE, delegate.cb_menu_remove),
		(None, None),		# Separator
		(gtk.STOCK_PREFERENCES, delegate.cb_menu_preferences),
		(gtk.STOCK_QUIT, delegate.cb_menu_quit)
		]
	return _make_menu(items, user_info)

def make_window_menu(delegate, user_info):
	""" 
	Makes a context menu for a the window
	
	@param delegate: The object to receive menu callbacks 
	@type delegate: an object. 
	
	@param user_info: Passed as user_info with the callbacks
	@type user_info: an object.    
	""" 
	# menu items.
	items = [
		(gtk.STOCK_PREFERENCES, delegate.cb_menu_preferences),
		(gtk.STOCK_QUIT, delegate.cb_menu_quit)
		]
	return _make_menu(items, user_info)

def _make_menu(items, user_info):
	cmenu = gtk.Menu()    
	# Create the menu items
	for (name, callback) in items:
		menu_item = gtk.ImageMenuItem(name)
		cmenu.append(menu_item)
		if callback:
			menu_item.connect_object ("activate", callback, user_info)
	
	cmenu.show_all()
	return cmenu
