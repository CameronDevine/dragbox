
AC_PREREQ(2.57)
AC_INIT(dragbox, 0.4.0)
AC_CONFIG_SRCDIR(Dragbox/__init__.py)
AM_INIT_AUTOMAKE

AM_MAINTAINER_MODE

dnl options

AC_ARG_ENABLE(debug,
	AS_HELP_STRING(--enable-debug, enable debug @<:@default=no@:>@),
	[debug_enabled=$enableval],
	[debug_enabled=no])

dnl
dnl check for python 3 or later
dnl
AM_PATH_PYTHON([3.0])

dnl
dnl check for python modules
dnl
AC_PYTHON_MODULE(gi, exit)
AC_PYTHON_MODULE(dbus, exit)

AC_MSG_CHECKING([for GTK 3 via PyGObject])
if "$PYTHON" -c "import gi; gi.require_version('Gtk', '3.0'); from gi.repository import Gtk" >/dev/null 2>&1; then
	AC_MSG_RESULT([yes])
else
	AC_MSG_ERROR([PyGObject with GTK 3.0 is required])
fi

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
echo debug ...... $debug_enabled
