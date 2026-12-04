"""Reproducible desktop edit/save timings with synthetic data and Qt-only renders."""
import argparse,json,os,shutil,statistics,subprocess,sys,tempfile,time
from dataclasses import replace
from datetime import datetime,timedelta
from pathlib import Path
from unittest.mock import patch

os.environ['QT_QPA_PLATFORM']='offscreen'
root=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(root),str(root/'tests')]
parser=argparse.ArgumentParser()
parser.add_argument('report',type=Path);parser.add_argument('--baseline-ref')
parser.add_argument('--repetitions',type=int,default=9);parser.add_argument('--no-screenshots',action='store_true')
args=parser.parse_args();args.report.mkdir(parents=True,exist_ok=True)
overlay=tempfile.TemporaryDirectory(prefix='gtm-editor-baseline-')
if args.baseline_ref:
    # Load the previous implementations alongside unchanged package modules.
    # No checkout, real profile or installed application is modified.
    import gametime
    for name in ('qt_ui','qt_budgets','qt_budget_drafts','qt_restriction_steps','qt_session_choices','qt_step_targets'):
        source=subprocess.check_output(['git','show',args.baseline_ref+':gametime/'+name+'.py'],cwd=root)
        (Path(overlay.name)/(name+'.py')).write_bytes(source)
    shutil.copy2(root/'gametime/app.ico',Path(overlay.name)/'app.ico')
    shutil.copytree(root/'gametime/icons',Path(overlay.name)/'icons')
    gametime.__path__.insert(0,overlay.name)

from PySide6.QtCore import QCoreApplication,QEvent
from PySide6.QtGui import QFontDatabase
from test_qt_ui import QtInterfaceTests
from gametime.qt_budgets import new_rule
from gametime.restriction_policy import new_plan,step
from gametime.session_choices import defaults
from gametime.wellbeing import target

QtInterfaceTests.setUpClass()
for name in ('segoeui.ttf','segoeuib.ttf','seguisb.ttf','segoeuii.ttf'):
    QFontDatabase.addApplicationFont(str(Path(os.environ['WINDIR'])/'Fonts'/name))
case=QtInterfaceTests();case.enterContext(patch('gametime.overlay.CountdownOverlay._native_styles'));case.setUp()
try:
    app=case.app;rules=[];plans={}
    for n in range(7):
        key=f'fixture-{n}';rule=new_rule(f'Fixture budget {n}',[target('site',f'site{n}.example.com')],key)
        rule['enabled']=True;rules.append(rule)
        plan=new_plan();action=step('notify',2,popup=True)
        if n==0:action.update(time_mode='sessions',session_choice=defaults())
        else:action.update(time_mode='usage',offset=600)
        plan['steps']=[action];plans[key]=plan
    settings=replace(app.settings,wellbeing_rules=rules,restriction_plans=plans)
    app.store.save_settings(settings);app.settings=app.catalog.settings=settings
    app.budget_editor.saved(settings);app.wellbeing.configure(datetime.now().astimezone())
    app.switch_page(5);app.show();case.pump(.05)
    now=datetime.now().astimezone();day=now.date().isoformat()
    with case.store.db:
        case.store.db.executemany('INSERT OR REPLACE INTO activity_sessions VALUES (?,?,?,?,?)',
            [('site',f'site{n%50}.example.com',(now-timedelta(seconds=n*20+10)).timestamp(),
              (now-timedelta(seconds=n*20)).timestamp(),day) for n in range(6400)])
    timings={name:[] for name in ('open','edit','draft','save')}
    def measure(name,action):
        start=time.perf_counter();result=action()
        QCoreApplication.sendPostedEvents(None,QEvent.DeferredDelete);case.qt.processEvents()
        timings[name].append((time.perf_counter()-start)*1000)
        return result
    for n in range(args.repetitions):
        measure('open',lambda:app.budget_editor.show_editor('fixture-0'))
        card=app.budget_editor.steps.cards[0]
        measure('edit',lambda:card.choices.question.setText('A changed question '+str(n)))
        measure('draft',app.budget_editor.drafts.flush)
        assert measure('save',app.save_budgets),app.budget_error.text()
        assert app.store.settings().restriction_plans['fixture-0']['steps'][0]['session_choice']['question']=='A changed question '+str(n)
    results={name:{'median_ms':round(statistics.median(values),2),'samples_ms':[round(v,2) for v in values]} for name,values in timings.items()}
    results['fixture']={'budgets':7,'history_rows':6400,'repetitions':args.repetitions,'baseline_ref':args.baseline_ref}
    (args.report/'timings.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(json.dumps(results,indent=2))
    if not args.no_screenshots:
        for language in ('hu','en'):
            app.set_language(language)
            for key in ('fixture-0','fixture-1'):
                app.budget_editor.show_editor(key);card=app.budget_editor.steps.cards[0]
                field=card.choices.question if key=='fixture-0' else card.minutes
                for width,height in ((1280,900),(1000,700)):
                    app.resize(width,height);case.pump(.03);app.budget_scroll.ensureWidgetVisible(field);case.pump(.03)
                    assert field.isVisible()
                    assert app.grab().save(str(args.report/f'editor-{language}-{key}-{width}.png'))
finally:
    case.tearDown();case.doCleanups();overlay.cleanup()
