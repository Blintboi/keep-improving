"""Render only the test application's widgets; no desktop capture session."""
import os,sys,json
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
root=Path(__file__).resolve().parent.parent;sys.path[:0]=[str(root),str(root/'tests')]
from PySide6.QtGui import QFontDatabase
from test_todos_ui import TodoUiTests
from gametime.todos import Todos
from gametime.qt_todos import show_widget

report=Path(sys.argv[1]);report.mkdir(parents=True,exist_ok=True)
TodoUiTests.setUpClass()
for font in ('segoeui.ttf','segoeuib.ttf','seguisb.ttf'):
    QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/font))
case=TodoUiTests();case.setUp()
try:
    app=case.app;app.assets_timer.stop();app.show();model=Todos(case.store);today=model.today()
    main=model.add('Heti terv / Weekly plan');one=model.add('Vázlat elkészítése / Prepare outline',main);model.add('Átnézés / Review',main)
    model.promise(main,True,today);model.check(one,True,today);done=model.add('Séta / Walk');model.promise(done,True,today);model.check(done,True,today)
    model.add('Egy hosszabb teendő több szóból, amely keskeny ablakban is olvasható')
    for lang in ('hu','en'):
        app.set_language(lang)
        for w,h in ((1000,700),(1280,900)):
            app.resize(w,h);app.switch_page(7);case.pump(.08);assert app.grab().save(str(report/f'todos-{lang}-{w}.png'))
            app.switch_page(1);app.statistics.todo_toggle.setChecked(True);app.statistics.todo_history.show();case.pump(.08);assert app.grab().save(str(report/f'history-{lang}-{w}.png'))
        show_widget(app);app.todo_widget.resize(490,480);case.pump(.08);assert app.todo_widget.grab().save(str(report/f'widget-{lang}.png'));app.todo_widget.hide()
    (report/'renders.json').write_text(json.dumps({'languages':['hu','en'],'sizes':['1000x700','1280x900','490x480'],'capture':'Qt widget renders only','desktop_capture_started':False}),encoding='utf-8')
finally:case.tearDown();case.doCleanups()
