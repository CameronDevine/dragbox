bin_SCRIPTS = dragbox	


EXTRA_DIST =  \
        $(bin_SCRIPTS)

SUBDIRS = Dragbox glade doc

epydoc:
	epydoc -o epydocs -n Dragbox --no-frames Dragbox

checkinstall:
	checkinstall --pkgname=dragbox --arch=all --pkggroup=utils --pkgsource="http://www.student.lu.se/~cif04usv/" --maintainer="Ulrik Sverdrup <ulrik.sverdrup@gmail.com>" --deldoc=yes