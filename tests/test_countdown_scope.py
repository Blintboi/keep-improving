"""Overlapping budgets change the next event, never the activity's placement."""
from dataclasses import replace
from datetime import datetime,timedelta
import unittest
from unittest.mock import Mock,patch
import test_budget_countdowns as fixture
from gametime.qt_budgets import new_rule
from gametime.restriction_policy import new_plan,step
from gametime.tracker import Sample
from gametime.wellbeing import target
from gametime.activities import countdown_rule
from gametime.qt_countdown_targets import CountdownTargets


class CountdownScopeTests(unittest.TestCase):
    setUpClass=classmethod(fixture.BudgetCountdownTests.setUpClass.__func__)
    setUp=fixture.BudgetCountdownTests.setUp
    tearDown=fixture.BudgetCountdownTests.tearDown
    pump=fixture.BudgetCountdownTests.pump
    field=fixture.BudgetCountdownTests.field
    click=fixture.BudgetCountdownTests.click

    def configure(self):
        specific=new_rule('YouTube',[target('site','youtube.com'),target('site','studio.youtube.com')],'youtube')
        broad=new_rule('Sleep mode',[target('site','youtube.com'),target('site','studio.youtube.com'),target('site','other.example')],'sleep')
        specific.update(enabled=True,seconds=3600); broad.update(enabled=True,seconds=3600)
        regular=new_plan(); regular['steps']=[step('break',1800,usage=True),step('cover',3600,usage=True)]
        closing=new_plan(); clock=step('cover',usage=True); clock.update(time_mode='clock',clock_minute=23*60)
        closing['steps']=[clock]
        settings=replace(self.app.settings,wellbeing_rules=[broad,specific],
            restriction_plans={'youtube':regular,'sleep':closing},budget_usage_limits={'sleep':False},
            counter_overlays={'youtube':{'overlay_x':.85,'overlay_y':.1},'sleep':{'overlay_x':1,'overlay_y':.6}})
        self.store.save_settings(settings); self.app.settings=self.app.catalog.settings=settings
        self.app.budget_editor.saved(settings)
        self.app.browser_bridge=Mock(); self.app.browser_bridge.website.return_value='youtube.com'
        self.app.browser_bridge.redirect_budget.return_value=''
        self.now=(datetime.now().astimezone()+timedelta(days=1)).replace(hour=22,minute=0,second=0,microsecond=0)
        self.sample=Sample(self.now,100,r'C:\Apps\brave.exe','fixture:browser')

    def show_runtime(self,current):
        self.app.wellbeing.tick(current,'youtube.com'); self.app.restrictions.prepare(current.wall)
        with patch('gametime.qt_ui.win32.sample',return_value=current): self.app.update_overlay()
        self.assertTrue(self.app.overlay.isVisible())
        return self.app.overlay.geometry()

    def test_saved_budget_preview_matches_live_during_overlapping_clock_deadline(self):
        self.configure(); editor=self.app.budget_editor
        editor.show_editor('youtube'); editor.appearance.click(); window=self.app._dialogs[-1]
        self.field(window,'Horizontal (px)').setValue(137); self.field(window,'Vertical (px)').setValue(219)
        self.click(window,'Preview (10s)'); preview=self.app.overlay.geometry()
        self.click(window,'Save'); self.app.save_budgets()
        self.assertFalse(self.app.budget_error.text())
        first=self.show_runtime(self.sample)
        self.assertEqual(self.app.overlay_timer_view(self.sample).key,'youtube')
        self.assertEqual(first,preview)
        later=replace(self.sample,wall=self.now+timedelta(minutes=55),awake=3400)
        second=self.show_runtime(later)
        self.assertEqual(self.app.overlay_timer_view(later).key,'sleep')
        self.assertEqual(self.app.overlay.seconds,300)
        self.assertEqual(second,preview)
        self.assertEqual(self.store.settings().counter_overlays['sleep'],{'overlay_x':1,'overlay_y':.6})

    def test_activity_editor_uses_specific_budget_and_preserves_explicit_override(self):
        self.configure()
        targets=CountdownTargets(self.app)
        self.assertEqual(targets.rule('site:youtube.com')['id'],'youtube')
        self.assertEqual(targets.profile('site:youtube.com')['overlay_x'],.85)
        self.app.settings=self.app.catalog.settings=replace(self.app.settings,
            activity_overlays={'site:youtube.com':{'overlay_x':.3,'overlay_y':.2,'overlay_font_size':36}})
        self.assertEqual(targets.profile('site:youtube.com')['overlay_x'],.3)
        first=self.show_runtime(self.sample)
        later=replace(self.sample,wall=self.now+timedelta(minutes=55),awake=3400)
        self.assertEqual(self.show_runtime(later),first)
        self.assertEqual(self.app.overlay.font_size,36)
        self.assertEqual(self.app.overlay_timer_view(later).key,'sleep')

    def test_hidden_specific_counter_falls_back_to_visible_budget(self):
        self.configure()
        self.app.settings=self.app.catalog.settings=replace(self.app.settings,
            wellbeing_rules=[{**rule,'overlay':False} if rule['id']=='youtube' else rule for rule in self.app.settings.wellbeing_rules])
        self.show_runtime(self.sample)
        self.assertEqual(self.app.overlay_timer_view(self.sample).key,'sleep')
        from gametime.overlay import placement
        expected=placement(self.app.overlay.screen().geometry(),self.app.overlay.size(),1,.6)
        self.assertEqual((self.app.overlay.x(),self.app.overlay.y()),expected)

    def test_game_rtss_keeps_specific_position_when_clock_event_takes_over(self):
        self.configure(); game=self.games[0]
        rules=[{**rule,'members':[target('game',game.id)]+([target('game',self.games[1].id)] if rule['id']=='sleep' else [])}
               for rule in self.app.settings.wellbeing_rules]
        self.app.settings=self.app.catalog.settings=replace(self.app.settings,wellbeing_rules=rules,overlay_rtss_auto=True)
        self.app.browser_bridge=None
        current=replace(self.sample,path=str(self.exe),identity='fixture:game')
        self.app.tracker.active=game; self.app.tracker.identity=current.identity
        positions=[]
        for minute,key in ((0,'youtube'),(55,'sleep')):
            current=replace(current,wall=self.now+timedelta(minutes=minute),awake=100+minute*60)
            self.app.wellbeing.tick(current); self.app.restrictions.prepare(current.wall)
            with patch('gametime.qt_ui.win32.sample',return_value=current),patch.object(self.app,'rtss_available',return_value=True), \
                 patch.object(self.app.rtss,'present',return_value=True) as present:
                self.app._overlay_desktop_until=0; self.app.update_overlay()
                positions.append(present.call_args.args[3])
            self.assertEqual(self.app.overlay_timer_view(current).key,key)
        self.assertEqual(positions[0],positions[1]); self.assertEqual(positions[0][:2],(.85,.1))


class AppearancePriorityTests(unittest.TestCase):
    def test_specificity_and_stable_identity_ignore_deadline_limit_and_rule_order(self):
        member=target('site','music.youtube.com')
        category=new_rule('All sites',[target('category','sites')],'category')
        parent=new_rule('YouTube',[target('site','youtube.com')],'parent')
        exact=new_rule('Music',[member],'exact')
        group=new_rule('Group',[member,target('site','other.example')],'group')
        rules=[category,parent,group,exact]
        for rule in rules: rule['enabled']=True
        for ordered in (rules,list(reversed(rules))):
            self.assertEqual(countdown_rule(member,ordered)['id'],'exact')
            self.assertEqual(countdown_rule(member,[category,parent])['id'],'parent')
            a={**exact,'id':'a','seconds':86400}; b={**exact,'id':'b','seconds':0}
            self.assertEqual(countdown_rule(member,[b,a])['id'],'a')
            self.assertEqual(countdown_rule(member,[a,b])['id'],'a')


if __name__=='__main__': unittest.main()
