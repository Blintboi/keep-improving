"""Synthetic UI tick/conflict timings; no real profile or desktop capture."""
import argparse,json,os,statistics,sys,time
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM']='offscreen'
root=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(root),str(root/'tests')]
from test_qt_ui import QtInterfaceTests
from gametime.model import Game
from gametime.qt_budgets import new_rule
from gametime.wellbeing import target
from gametime.budget_conflicts import warning

parser=argparse.ArgumentParser();parser.add_argument('report',type=Path);args=parser.parse_args()
args.report.mkdir(parents=True,exist_ok=True)
QtInterfaceTests.setUpClass()
case=QtInterfaceTests();case.enterContext(patch('gametime.overlay.CountdownOverlay._native_styles'));case.setUp()
try:
    app=case.app;editor=app.budget_editor
    games=[Game('fixture:'+str(n),'Fixture '+str(n),'Steam',str(case.base/f'game-{n}')) for n in range(200)]
    case.store.upsert(games);app.catalog.games.update((game.id,game) for game in games)
    rules=[new_rule('Budget '+str(n),[target('site','shared.example'),target('site',f'site-{n}.example')],f'budget-{n}') for n in range(40)]
    for rule in rules:rule['enabled']=True
    settings=replace(app.settings,wellbeing_rules=rules)
    app.settings=app.catalog.settings=settings;case.store.save_settings(settings);editor.saved(settings)
    app.show();app.switch_page(2);case.pump(.03);app.assets_timer.stop();editor.drafts.timer.stop()
    results={}
    def measure(name,action,count=30):
        values=[];queries=[0]
        def trace(sql):
            if sql.lstrip().upper().startswith('SELECT'):queries[0]+=1
        case.store.db.set_trace_callback(trace)
        try:
            for _ in range(count):
                start=time.perf_counter();action();values.append((time.perf_counter()-start)*1000)
        finally:case.store.db.set_trace_callback(None)
        results[name]={'median_ms':round(statistics.median(values),3),'selects':queries[0],'iterations':count}
    measure('settings_tick',app.render_tick)
    measure('library_render',app.render,count=10)
    editor.show_editor('budget-0');measure('editor_conflicts',lambda:warning(editor))
    editor.show_list();measure('list_conflicts',lambda:warning(editor))
    results['fixture']={'additional_games':200,'budgets':40}
    (args.report/'timings.json').write_text(json.dumps(results,indent=2),encoding='utf-8');print(json.dumps(results))
finally:
    case.tearDown();case.doCleanups()
