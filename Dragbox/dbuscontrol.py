"""D-Bus integration for Dragbox."""

from __future__ import annotations

from utils import print_debug


class Error(Exception):
	pass


class ServiceUnavailable(Error):
	pass


class NotEnabledError(ImportError, Error):
	pass


def _clear_dbus_environment():
	"""Unset stale D-Bus session environment."""
	from os import unsetenv

	bus_address_env_name = "DBUS_SESSION_BUS_ADDRESS"
	print_debug("Unsetting %s, to defend against stale environment" % bus_address_env_name)
	unsetenv(bus_address_env_name)


_clear_dbus_environment()
try:
	import dbus
	import dbus.service
	from dbus.mainloop.glib import DBusGMainLoop

	DBusGMainLoop(set_as_default=True)
except Exception as exc:
	raise NotEnabledError("Dbus not available") from exc


default_object_path = "/default"
service_interface = "org.gna.DragboxInterface"
default_service_name = "org.gna.dragbox"


class Service(dbus.service.Object):
	"""Provide a D-Bus server controller."""

	def __init__(self, bus_name, object_path=default_object_path):
		super().__init__(bus_name, object_path)
		self._callbacks = {}

	def connect(self, signal_name, callback):
		self._callbacks[signal_name] = callback

	def _emit(self, signal_name, *args):
		callback = self._callbacks.get(signal_name)
		if callback:
			callback(self, *args)

	@dbus.service.method(service_interface)
	def send_file(self, f):
		self.send_files([f])

	@dbus.service.method(service_interface)
	def send_files(self, data):
		self._emit("files-received", data)

	@dbus.service.method(service_interface)
	def send_text(self, t):
		self.send_texts([t])

	@dbus.service.method(service_interface)
	def send_texts(self, data):
		self._emit("texts-received", data)

	@dbus.service.method(service_interface)
	def activate(self):
		self._emit("activate")

	@dbus.service.method(
		service_interface,
		out_signature="asas",
		async_callbacks=("send_callback", "error_callback"),
	)
	def get_data(self, send_callback, error_callback):
		self._emit("data-requested", send_callback, error_callback)


def make_service(identifier=None):
	service_name = _make_service_name(identifier)
	session_bus = dbus.SessionBus()
	bus_name = dbus.service.BusName(service_name, bus=session_bus)
	return Service(bus_name, object_path=default_object_path)


def _make_service_name(identifier):
	if identifier:
		accept = "abcdefghijklmnopqrstuvwxyz"
		name = "".join(c for c in identifier.lower() if c in accept)
		identifier = name
	if not identifier:
		return default_service_name
	return default_service_name + "." + identifier


def _get_dbus_interface(bus):
	dbus_name = "org.freedesktop.DBus"
	dbus_object_path = "/org/freedesktop/DBus"
	dbusobj = bus.get_object(dbus_name, dbus_object_path)
	return dbus.Interface(dbusobj, dbus_name)


def _get_dbus_session_bus():
	try:
		return dbus.SessionBus()
	except Exception as exc:
		raise ServiceUnavailable("Could not get dbus session bus") from exc


def list_names():
	bus = _get_dbus_session_bus()
	iface = _get_dbus_interface(bus)
	bus_names = iface.ListNames()
	for name in bus_names:
		if name.startswith(default_service_name):
			if name == default_service_name:
				yield "(default)"
			else:
				yield name.replace(default_service_name + ".", "")


class Connection(object):
	"""Connection to a running Dragbox instance."""

	def __init__(self, identifier=None):
		bus = _get_dbus_session_bus()
		service_name = _make_service_name(identifier)
		dbusiface = _get_dbus_interface(bus)
		if dbusiface.NameHasOwner(service_name):
			proxy_obj = bus.get_object(service_name, default_object_path)
			if proxy_obj:
				self.iface = dbus.Interface(proxy_obj, service_interface)
				return
		self.iface = None
		raise ServiceUnavailable("%s not found" % service_name)

	def get_interface(self):
		return self.iface
