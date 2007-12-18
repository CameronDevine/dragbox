
AC_PREREQ(2.57)
AC_INIT(dragbox, 0.3.0~beta1)
AC_CONFIG_SRCDIR(Dragbox/__init__.py)
AM_INIT_AUTOMAKE

AM_MAINTAINER_MODE

dnl options

AC_ARG_ENABLE(dbus,
	AS_HELP_STRING(--disable-dbus, disable dbus @<:@default=no@:>@),
	[dbus_enabled=$enableval],
	[dbus_enabled=yes])

AC_ARG_ENABLE(debug,
	AS_HELP_STRING(--enable-debug, enable debug @<:@default=no@:>@),
	[debug_enabled=$enableval],
	[debug_enabled=no])

dnl
dnl check for python 2.4 or later
dnl i don't know how to avoid python 3.0 issues here
dnl
AM_PATH_PYTHON([2.4])

dnl
dnl check for python modules
dnl
AC_PYTHON_MODULE(pygtk, exit)
AC_PYTHON_MODULE(gtk, exit)
AC_PYTHON_MODULE(gtk.glade, exit)
AC_PYTHON_MODULE(gnomevfs, exit)
AC_PYTHON_MODULE(gnome.ui, exit)
AC_PYTHON_MODULE(gconf, exit)
AC_PYTHON_MODULE(dbus)
if test $HAVE_PYMOD_DBUS = no
then
	dbus_enabled=no
fi

AS_AC_EXPAND(DBUS_ENABLED, $dbus_enabled)
AS_AC_EXPAND(DEBUG_ENABLED, $debug_enabled)

dnl
dnl make sure we output gladedir expanded to our python files
dnl


AS_AC_EXPAND(PREFIX, $prefix)
AC_SUBST(PREFIX)

mydatadir="${datadir}/dragbox"
AS_AC_EXPAND(DATADIR, $datadir)
AS_AC_EXPAND(MYDATADIR, $mydatadir)


AC_OUTPUT([
Makefile
Dragbox/Makefile
Dragbox/version.py
data/Makefile
doc/Makefile
])

echo
echo Configured dragbox
echo dbus ....... $dbus_enabled
echo debug ...... $debug_enabled
