sources = \
        main.py \
        window.py \
        dragitem.py \
        __init__.py \
        utils.py \
        dbuscontrol.py \
        preferences.py \
        preferences_controller.py

generated = \
        globals.py

cleanfiles=$(sources:.py=.pyc) $(generated:.py=.pyc)

dragboxdir=${pythondir}/Dragbox

dragbox_PYTHON = \
        $(sources) \
        $(generated)

DISTCLEANFILES = \
        $(generated)

CLEANFILES = \
        $(cleanfiles)

EXTRA_DIST =  \
        $(dragbox_PYTHON)
