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
from os import path

FILE_TYPE = "file"
TEXT_TYPE = "text"
DATA_TYPE = "data"

TARGET_TYPE_TEXT = 80
TARGET_TYPE_URI_LIST = 81

text_targets = gtk.target_list_add_text_targets([], TARGET_TYPE_TEXT)
file_targets = gtk.target_list_add_uri_targets([], TARGET_TYPE_URI_LIST)

def make_item(obj, type):
	if type == FILE_TYPE:
		item = FileItem(obj)
	else:
		item = TextItem(obj)
	return item

class ItemView(gtk.Bin):
	"""
	A widget to display one drag item

	Signals:
	activate: parameters: item
	clicked: clicked with other button, parameters: item, event
	close: close button clicked, paramters: item
	dragged: item was dragged successfully, parameters: item, success
	"""
	__gtype_name__ = "ItemView"
	
	def __init__(self, item):
		"""
		Create widget for item
		"""
		super(ItemView, self).__init__()

		self.button = gtk.Button("Placeholder Button", use_underline=False)
		self.button.set_relief(gtk.RELIEF_NONE)
		self.label = self.button.get_children()[0] #this is a label
		self.label.set_justify(gtk.JUSTIFY_LEFT)

		# Create a hbox to contain the dragitem and
		# a close button on the side
		hbox = gtk.HBox(False,0)
		hbox.pack_start(self.button, True, True, 0)
		
		# close button
		closebtn = gtk.Button("")
		image = gtk.Image()
		image.set_from_stock(gtk.STOCK_CLOSE, gtk.ICON_SIZE_MENU)
		image.set_padding(0,0)
		image.set_alignment(0, 0)
		closebtn.set_image(image)
		closebtn.set_relief(gtk.RELIEF_NONE)
		closebtn.connect("clicked", self._cb_close_button, hbox)
		closebtn.set_property("can-focus", False)
		closebtn.set_property("height-request", 22)
		closebtn.set_property("width-request", 22)
		
		alignment = gtk.Alignment()
		alignment.add(closebtn)
		alignment.set(1, 0, 0, 0)
		hbox.pack_start(alignment, False,False,0)

		event_box = gtk.EventBox()
		event_box.add(hbox)

		self.add(event_box)
		self.__child = event_box
		self.__child.show_all()

		self.set_item(item)
		self.setup_signals()
		self.set_as_drag_source()

		tip = self.item.get_description()
		tools = gtk.Tooltips()
		tools.set_tip(event_box, tip)
	
	def setup_signals(self):
		self.button.connect("clicked", self._cb_activate )
		self.button.connect("button-press-event", self._cb_other_click)

	def set_as_drag_source(self):
		""" 
		Make self a drag source
		""" 
		self.button.drag_source_set(gtk.gdk.BUTTON1_MASK,
				self.item.get_targets(),
				gtk.gdk.ACTION_DEFAULT | gtk.gdk.ACTION_COPY | gtk.gdk.ACTION_MOVE | gtk.gdk.ACTION_LINK)
		self.button.connect("drag-data-get", self._cb_drag_send)
		self.button.connect("drag-end", self._cb_drag_end)

	# common widget-children stuff
	def do_size_request (self, requisition):
		requisition.width, requisition.height = self.__child.size_request ()

	def do_size_allocate (self, allocation):
		self.__child.size_allocate (allocation)

	def do_forall (self, include_internals, callback, user_data):
		callback (self.__child, user_data)
	
	def _cb_close_button(self, widget, event):
		self.emit("close", self.item)
	
	def _cb_activate(self, widget):
		self.emit("activate", self.item)
	
	def _cb_other_click(self, widget, event):
		self.emit("clicked", self.item, event)
	
	def _cb_drag_end(self, widget, context):
		""" 
		Called when a drag ends
		""" 
		success = False
		if context.dest_window:	
			# Successful drag
			success = True
		self.emit("dragged", self.item, success)

	def _cb_drag_send(self, widget, context, selection, target_type, event_time):
		""" 
		Write data for drop operation to active selection
		""" 
		self.item.write_to_selection(selection, target_type)
		return True
	
	def get_widget(self):
		return self.button

	def get_item(self):
		return self.item

	def set_item(self, obj):
		"""
		Set the represented object
		"""
		self.item = obj;
		
		def ellipsize(s, width, mark=".."):
			"""
			ellipsize (middle of) string s to width using mark

			for example ellipsize("python for all", 7, "..")
			produces "pyt..ll"
			"""
			if len(s) < width:
				return s
			mark_len = len(mark)
			tail = (width - mark_len)//2
			return u"".join((s[:width - tail - mark_len], mark, s[-tail:]))
		
		icon = self.item.get_icon()
		name = self.item.get_name()
		if icon:
			icon_widget = gtk.Image()
			icon_widget.set_from_pixbuf(icon)
			self.button.set_image(icon_widget)

			line_length = 35
			# work around underline bug
			name = name.replace("_", "__")
		else:
			line_length = 45

		lines = name.split("\n")
		name = u"\n".join(ellipsize(line, line_length) for line in lines)
		self.button.set_label(name)
		
		self.button.set_alignment(0, 0.5)

gobject.type_register(ItemView)
gobject.signal_new("activate", ItemView, gobject.SIGNAL_RUN_LAST,
		gobject.TYPE_BOOLEAN, (gobject.TYPE_PYOBJECT, ))
gobject.signal_new("clicked", ItemView, gobject.SIGNAL_RUN_LAST,
		gobject.TYPE_BOOLEAN, (gobject.TYPE_PYOBJECT, gobject.TYPE_PYOBJECT))
gobject.signal_new("close", ItemView, gobject.SIGNAL_RUN_LAST,
		gobject.TYPE_BOOLEAN, (gobject.TYPE_PYOBJECT, ))
gobject.signal_new("dragged", ItemView, gobject.SIGNAL_RUN_LAST,
		gobject.TYPE_BOOLEAN, (gobject.TYPE_PYOBJECT, gobject.TYPE_INT))
		
class Item (object):
	maxtiplen = 512
	def __init__(self, obj, type):
		self.object = obj
		self.type = type
	
	def get_type(self):
		return self.type
	
	def get_description(self):
		"""
		Return a long description

		Normally this is the tooltip text
		"""
		tip = self.object
		if len(tip) > self.maxtiplen:
			message = "\nContinued: %.1f KiB text total" % (len(tip)/1024.0)
			tip = tip[:self.maxtiplen] + "  [...]" + message
		return tip

	def get_name(self):
		"""
		Return short description
		"""
		pass

	def write_to_selection(self, selection, target_type):
		"""
		Tells the dragitem to write its representation to
		the selection with the type target_type
		"""
		if target_type == TARGET_TYPE_TEXT:
			selection.set_text(self.object, -1)
		else:
			from utils import print_error
			print_error("error with drag types?")

	def get_icon(self):
		"""
		Return an icon as a pixbuf or None
		"""
		return None

	def is_valid(self):
		return True

	def get_human_readable(self):
		"""
		Returns the preferred readable form of the dragitem
		"""
		return str(self.object)

class TextItem (Item):
	def __init__(self, obj):
		super(TextItem, self).__init__(obj, TEXT_TYPE)

	def get_name(self):
		lines = self.object.strip().split("\n", 3)
		return '"' + "\n".join(lines[:3]) + '"'

	def get_targets(self):
		return text_targets

	def print_to_stdout(self, print_path=False, null_terminate=False):
		"""
		Print the represented object to stdout
		"""
		from sys import stdout
		text = self.object
		stdout.write(text)
		
class FileItem (Item):
	def __init__(self, obj):
		super(FileItem, self).__init__(obj, FILE_TYPE)

	def get_name(self):
		# find basename of file and display it
		(pa, item) = path.split(self.object)
		if not item: item = pa;
		return item

	def get_icon(self):
		from utils import get_icon_for_uri
		uri = self.get_uri()
		icon = get_icon_for_uri(uri, icon_size=48)
		return icon
	
	def get_targets(self):
		return text_targets + file_targets

	def write_to_selection(self, selection, target_type):
		"""
		Tells the dragitem to write its representation to
		the selection with the type target_type
		"""
		if target_type == TARGET_TYPE_URI_LIST:
			uri = self.get_uri()
			out = [uri]
			
			selection.set_uris(out)
		else:
			return super(FileItem, self).write_to_selection(selection, target_type)
			
	def print_to_stdout(self, print_path=False, null_terminate=False):
		"""
		Print the represented object to stdout
		"""
		from sys import stdout
		if print_path:
			text = self.object
		else:
			text = self.get_uri()
		stdout.write(text)
		if null_terminate:
			stdout.write("\0")
		else:
			stdout.write("\n")  # print empty line at end of snippet
		
	def get_uri(self):
		"""
		Returns the uri of the dragitem
		Throws if not FILE_TYPE
		"""
		from gnomevfs import get_uri_from_local_path
		uri = get_uri_from_local_path(self.object)
		return uri

	def is_valid(self):
		"""
		Checks if the represented file still exists
		returns 0 if it does not exist
		"""
		uri = self.get_uri()
		from gnomevfs import exists
		return exists(uri)
