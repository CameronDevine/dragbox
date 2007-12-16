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

class Error(Exception):
	pass

class ServiceUnavailable(Error):
	pass

class NotEnabledError(ImportError, Error):
	pass

try:
	import dbus
	from dbus.mainloop.glib import DBusGMainLoop
	DBusGMainLoop(set_as_default=True)
	from dbus.gobject_service import ExportedGObject
except:
	raise NotEnabledError("Dbus not available")

import gobject

default_object_path = "/default"
service_interface = "org.gna.DragboxInterface"
service_name = "org.gna.dragbox"


class Service(ExportedGObject):
	"""
	Provides a dbus server controller
	Interface methods:
	* ping
	* send_files
	* send_texts
	"""
	__gtype_name__ = "Service"
	def __init__(self, bus_name, object_path=default_object_path):
		dbus.service.Object.__init__(self, bus_name, default_object_path)
		self.parent = None

	def set_delegate(self, delegate):
		"""
		set the delegate of the service
		@param delegate: The object receiving callbacks
		@type delegate: an object.
		"""
		self.parent = delegate
	
	@dbus.service.method(service_interface)
	def send_file(self, f):
		"""
		dbus service method
		remember to send absolute paths!
		@param data: List of files to send to service parent
		@type data: a string object.
		
		"""
		self.send_files([f])
		
	@dbus.service.method(service_interface)
	def send_files(self, data):
		"""
		dbus service method
		remember to send absolute paths!
		@param data: List of files to send to service parent
		@type data: a list object.
		
		"""
		if self.parent: self.parent.add_files(data)
	
	@dbus.service.method(service_interface)
	def send_text(self, t):
		"""
		dbus service method
		@param data: A string to send to service parent
		@type data: a string object.
		
		"""
		self.send_texts([t])
			
	@dbus.service.method(service_interface)
	def send_texts(self, data):
		"""
		dbus service method
		@param data: List of texts to send to service parent
		@type data: a list object.
		
		"""
		if self.parent: self.parent.add_texts(data)
	
	@dbus.service.method(service_interface)
	def ping(self):
		"""
		dbus service method
		Tests the dbus connection
		Sends activate_application
		
		"""
		if self.parent:
			self.parent.activate_application()
			return True
		return False
gobject.type_register(Service)

def make_service():
	"""
	Returns a Service object
	"""
	session_bus = dbus.SessionBus()
	bus_name = dbus.service.BusName(service_name, bus=session_bus)
	# return an instance of the Service
	return Service(bus_name)


class Connection(object):
	"""
	Tries to connect to previously started Service
	"""
	def __init__(self):
		bus = dbus.SessionBus()
		dbus_name = 'org.freedesktop.DBus'
		dbus_object_path = '/org/freedesktop/DBus'
		dbusobj = bus.get_object(dbus_name, dbus_object_path)

		# Check with dbus if service is available
		dbusiface = dbus.Interface(dbusobj, dbus_name)
		if dbusiface.NameHasOwner(service_name):
				proxy_obj = bus.get_object(service_name, default_object_path)
				self.iface = dbus.Interface(proxy_obj, service_interface)
				self.iface.ping()
		else:
			self.iface = None
			raise ServiceUnavailable("No running instance found")
			

	def get_interface(self):
		"""
		Returns the dbus interface to the "Service"
		"""
		return self.iface

	
