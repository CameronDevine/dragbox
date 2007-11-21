
AC_PREREQ(2.57)
AC_INIT(dragbox, 0.2.5~beta)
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
dnl check for python2.4
dnl
AM_PATH_PYTHON([2.4])

PKG_CHECK_MODULES(PYGTK, pygtk-2.0 >= 2.6)
AC_SUBST(PYGTK_CFLAGS)
AC_SUBST(PYGTK_LIBS)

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

gladedir="${datadir}/dragbox"
AS_AC_EXPAND(DATADIR, $datadir)
AS_AC_EXPAND(GLADEDIR, $gladedir)


AC_OUTPUT([
Makefile
Dragbox/Makefile
Dragbox/globals.py
glade/Makefile
doc/Makefile
])

echo
echo Ready to build dragbox
echo Options
echo dbus ....... $dbus_enabled
echo debug ...... $debug_enabled
