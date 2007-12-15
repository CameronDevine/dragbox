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

from sys import exit, argv
from os import path

from utils import print_error

class dragbox(object):
	u"""
	dragbox controller object
	
	"""
	
	def __init__(self):
		""" 
		This class runs one instance of dragbox
		+ Read commandline
		+ Try dbus connection
		+ Add items
		+ Run 
		""" 
		# Read commandline switches
		(files, texts, cli_flags) = self.read_opts(argv[1:])

		# Read from stdin
		from sys import stdin
		if not stdin.isatty():
			pipe_text = stdin.read()
			if pipe_text:
				texts += [pipe_text]
				
		nofork = cli_flags.get("no-fork") # there is a cli flag
		if not nofork:
			sent_to_dbus = self.try_dbus_send(files,texts)
			if sent_to_dbus:
				raise SystemExit # Done, sent to other running instance
			# Fork!
			from os import fork
			pid = fork()
			if pid:
				raise SystemExit
				
		from window import window_controller
		from window import DataController
		self.data = DataController(cli_flags)
		self.add_files(files)
		self.add_texts(texts)
		
		window_title = cli_flags.get("window-title", "Dragbox")
		self.wc = window_controller(self.data, window_title)
		self.wc.ready_window()
		try:
			from gtk import main
			main()
		except KeyboardInterrupt:
			# catch ctrl-c and exit nicely
			raise SystemExit
	
	def read_opts(self, argv):
		""" 
		Uses gnu getopt to read command line arguments
		returns (files, texts, options) 
		
		""" 
		from getopt import gnu_getopt, GetoptError
		short_opts = "nhf:t:vqpu0"
		long_opts = [
			'help', 'file=', 'text=', 'no-fork',
			'version', 'quiet' , 'paths', 'uris',
			'null-terminate', 'window-title='
			]
		try:
			(options, arguments) = gnu_getopt(argv, short_opts, long_opts)
		except GetoptError, exception:
			print_error("Sorry, %s" % exception) # prints "option * not recognized"
			self.print_usage()
		prefs = {}
		# Search for preferences
		for (o,a) in options: 
			if o in ("-h", "--help"):
				self.print_usage()
			elif o in ("-v", "--version"):
				self.print_version()
			elif o in ("-n", "--no-fork"):
				prefs["no-fork"] = True
				if not prefs.get("quiet"): # make sure we don't ow
					prefs["quiet"] = False
			elif o in ("-q", "--quiet"):
				prefs["quiet"] = True
			elif o in ("-p", "--paths"):
				prefs["paths"] = True
			elif o in ("-u", "--uris"):
				prefs["paths"] = False
			elif o in ("-0", "--null-terminate"):
				prefs["null"] = True
			elif o in ("--window-title"):
				prefs["window-title"] = a

		# Handle strongly typed items
		files = []
		texts = []
		for (o, a) in options:
			if o in ("-f", "--file"):
				path = self.check_file_exists(a, warn=True)
				if path: files.append(path) 
			elif o in ("-t", "--text"):
				texts.append(a)
		# Handle rest
		# Try if they are files
		text = ""
		for item in arguments :
			path = self.check_file_exists(item, warn=False)
			if path:
				files.append(path)
			else:
				text = text + " " + item
				
		# Take rest as one text block
		if text: texts.append(text)
		return (files, texts, prefs)
		
	def init_gnome(self): 
		""" 
		we have to init gnome properly
		"""  
		import globals
		from gnome import init, PARAM_APP_DATADIR, PARAM_ENABLE_SOUND
		properties = { 
				PARAM_APP_DATADIR : globals.data_dir,
				PARAM_ENABLE_SOUND : False 
			}
		init(u"dragbox", globals.version, properties=properties)
		
	def try_dbus_send(self, files, texts): 
		""" 
		Tries to connect ot already running instance, 
		if that fails starts a dbus service 
		 
		""" 
		from utils import print_debug, print_error
		from globals import dbus_enabled
		if dbus_enabled != "yes":
			return False #return with no success
			
		try:
			import dbuscontrol
		except ImportError, info:
			print_error(info)
			return False
		
		should_die = False
		
		try:
			dclient = dbuscontrol.client()
			iface = dclient.get_interface()
			if files: iface.send_files(files)
			if texts: iface.send_texts(texts)
			should_die = True
			print_debug("Sent files, quitting")
		except Exception, info:
			print_debug(info)
			print_debug("Trying to start dbus server")
			try:
				dserver = dbuscontrol.make_server()
				dserver.set_delegate(self)
			except Exception, info:
				print_debug(info)
				print_error("Failed to start dbus, might not be available")
 		return should_die
 		
	def check_file_exists(self, f, warn=True):
		""" 
		Checks if a file exists
		@param f: the local path to the file 
		@type f: a string object. 
		
		@param warn: If True, this method prints an error message and exits 
		@type warn: a bool object.    
		""" 
		p = path.abspath(f)
		if path.exists(p):
			return p
		if not warn:
			return None
		print_error("The file %s does not exist" % f)
		raise SystemExit(1)
		
	def add_files(self, flist):
		""" 
		Adds a list of files to the dragbox
		@param flist: List of absolute paths  
		@type flist: a list object.   
		 
		""" 
		from dragitem import FILE_TYPE
		 
		for f in flist:
			fileloc = path.abspath(f)
			self.data.add_item(fileloc, FILE_TYPE)

	def add_texts(self, tlist):
		""" 
		Adds a list of text to the dragbox
		@param tlist: List of strings 
		@type tlist: a list object.   
		 
		""" 
		from dragitem import  TEXT_TYPE
		 
		for text in tlist:
			self.data.add_item(text, TEXT_TYPE)

	def activate_application(self):
		""" 
		Activates, brings to front
		For dbus use 
		 
		""" 
		self.wc.show_window() #make sure it's in front
		
	def print_usage(self): 
		print """
Usage: %s [-nq] item [...]

    item                    add item to dragbox
                            added as file if it is a valid path
                        	
    -t, --text "text"       add text
    -f, --file file         add file

    --window-title name     set window title to name

    -n, --no-fork           don't fork (also disables use of dbus)
    
    The options below only apply with --no-fork:
    -q, --quiet             don't print dragged-in items
    -p, --paths             print paths of dragged-in files (default)
    -u, --uris              print uris of dragged-in files
    -0, --null-terminate    separate items' output with \\0, not \\n 
                      
	
    -h, --help              display this help
    -v, --version           display version information
		""" % "dragbox"
		raise SystemExit(1)
	def print_version(self):
		import globals
		print "%s %s\n\n%s" % (globals.package_name, globals.version, globals.copyright_info)
		raise SystemExit
