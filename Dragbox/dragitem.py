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
from os import path

FILE_TYPE = "file"
TEXT_TYPE = "text"
DATA_TYPE = "data"

TARGET_TYPE_TEXT = 80
TARGET_TYPE_URI_LIST = 81

text_targets = gtk.target_list_add_text_targets([], TARGET_TYPE_TEXT)
file_targets = gtk.target_list_add_uri_targets([], TARGET_TYPE_URI_LIST)


class dragitem(object):
	"""
	dragitem object, represents one draggable item
	
	"""
	
	def __init__(self, obj, type=TEXT_TYPE):
		self.widget = gtk.Button("Placeholder Button", use_underline=False)
		self.widget.set_relief(gtk.RELIEF_NONE)
		self.label = self.widget.get_children()[0] #this is a label
		self.label.set_justify(gtk.JUSTIFY_LEFT)

		if type == TEXT_TYPE:
			item = Text(obj, type)
		else:
			item = File(obj, type)
		self.set_object(item)

	def get_widget(self):
		"""
		accessor
		returns the represented widget
		
		"""
		return self.widget
	def get_type(self):
		"""
		Returns the data type of the represented object
		"""
		return self.type
	def get_targets(self):
		"""
		Returns the appropriate drag types for the represented
		object
		"""
		return self.object.get_targets()

	def get_object(self):
		return self.object
	def set_object(self, obj):
		"""
		Setter, sets the represented object
		on the dragitem
		
		"""
		self.object = obj;
		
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
		
		icon = self.object.get_icon()
		name = self.object.get_name()
		if icon:
			icon_widget = gtk.Image()
			icon_widget.set_from_pixbuf(icon)
			self.widget.set_image(icon_widget)

			line_length = 35
			# work around underline bug
			name = name.replace("_", "__")
		else:
			line_length = 45

		lines = name.split("\n")
		name = u"\n".join(ellipsize(line, line_length) for line in lines)
		self.widget.set_label(name)
		
		tip = self.object.get_description()
		tools = gtk.Tooltips()
		tools.set_tip(self.widget, tip)

		self.widget.set_alignment(0, 0.5)
	
	def write_to_selection(self, selection, target_type):
		"""
		Tells the dragitem to write its representation to
		the selection with the type target_type
		"""
		if target_type == TARGET_TYPE_URI_LIST and self.type == FILE_TYPE:
			uri = self.get_uri()
			out = [uri]
			
			selection.set_uris(out)
		elif target_type == TARGET_TYPE_TEXT:
			selection.set_text(self.object, -1)
		else:
			from utils import print_error
			print_error("error with drag types?")
			
	def print_to_stdout(self, print_path=False, null_terminate=False):
		"""
		Print the represented object to stdout
		"""
		from sys import stdout
		if self.type is TEXT_TYPE:
			text = self.object
			stdout.write(text)
			
		elif self.type is FILE_TYPE:
			if print_path:
				text = self.get_object()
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
		assert self.type is FILE_TYPE, "check_still_exists called on non-file"
		from gnomevfs import get_uri_from_local_path
		uri = get_uri_from_local_path(self.object)
		return uri

	def get_human_readable(self):
		"""
		Returns the preferred readable form of the dragitem
		"""
		return str(self.object)
	def still_exists(self):
		"""
		Checks if the represented file still exists
		returns 0 if it does not exist
		"""
		uri = self.get_uri()
		from gnomevfs import exists
		return exists(uri)

		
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


class Text (Item):
	def get_name(self):
		lines = self.object.strip().split("\n", 3)
		return '"' + "\n".join(lines[:3]) + '"'

	def get_targets(self):
		return text_targets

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
			
	def print_to_stdout(self, print_path=False, null_terminate=False):
		"""
		Print the represented object to stdout
		"""
		from sys import stdout
		text = self.object
		stdout.write(text)
		
class File (Item):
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
		if target_type == TARGET_TYPE_URI_LIST and self.type == FILE_TYPE:
			uri = self.get_uri()
			out = [uri]
			
			selection.set_uris(out)
		else:
			from utils import print_error
			print_error("error with drag types?")
			
	def print_to_stdout(self, print_path=False, null_terminate=False):
		"""
		Print the represented object to stdout
		"""
		from sys import stdout
		if print_path:
			text = self.get_object()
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
