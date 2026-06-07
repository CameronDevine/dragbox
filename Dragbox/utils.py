"""Utility helpers for Dragbox."""

from __future__ import annotations


def get_icon_for_uri(uri, icon_size=48):
	"""Return a pixbuf for the given URI, or None if unavailable."""
	from gi.repository import Gio, Gtk

	try:
		gfile = Gio.File.new_for_uri(uri)
		info = gfile.query_info("standard::icon", Gio.FileQueryInfoFlags.NONE, None)
		icon = info.get_icon()
		icon_theme = Gtk.IconTheme.get_default()
		icon_info = icon_theme.lookup_by_gicon(
			icon,
			icon_size,
			Gtk.IconLookupFlags.USE_BUILTIN,
		)
		if icon_info:
			return icon_info.load_icon()
	except Exception:
		return None
	return None


def run_process(proc, args):
	"""Launch a process."""
	from os import execvp, fork

	args = [proc] + args
	pid = fork()
	if not pid:
		try:
			execvp(proc, args)
		except Exception:
			print_error("Failed to run %s %s" % (proc, str(args)))
			raise SystemExit


def quit_dragbox():
	"""Terminate the GTK loop and exit."""
	from gi.repository import Gtk
	from sys import exit, stderr, stdout

	stdout.flush()
	stderr.flush()

	if Gtk.main_level():
		Gtk.main_quit()
	else:
		exit()


def print_error(string):
	"""Write an error to stderr."""
	from sys import stderr

	stderr.write("Error: " + str(string) + "\n")


def print_debug(string):
	"""Write a debug message to stderr when debugging is enabled."""
	from sys import stderr
	from version import debug_enabled

	if debug_enabled == "yes":
		stderr.write("Debug: " + str(string) + "\n")


def guess_destdir():
	"""Try to infer DESTDIR from the current script location."""
	from os import path
	from sys import argv
	from version import prefix

	pre = path.normpath(path.expanduser(prefix.strip()))
	if pre == "/":
		pre = "/bin"
	absp = path.normpath(path.abspath(argv[0]))
	datadir_index = absp.find(pre)
	if datadir_index == -1:
		return None
	datadir_guess = absp[:datadir_index]
	print_debug("It seems like DESTDIR is " + datadir_guess)
	return datadir_guess
