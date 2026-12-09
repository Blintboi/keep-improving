from datetime import date, timedelta
from dataclasses import replace
import os
import unittest
import test_qt_ui as fixtures


@unittest.skipUnless(os.name=='nt','Windows Qt required')
class StatisticsUsabilityTests(unittest.TestCase):
    setUpClass=classmethod(fixtures.QtInterfaceTests.setUpClass.__func__)
    setUp=fixtures.QtInterfaceTests.setUp
    tearDown=fixtures.QtInterfaceTests.tearDown
    pump=fixtures.QtInterfaceTests.pump

    def test_sessions_total_numeric_sort_filter_and_restart(self):
        from gametime.activity_sessions import record
        from datetime import datetime
        from pathlib import Path
        today=date.today().isoformat();start=datetime.now().astimezone().timestamp()
        with self.store.db:self.store.db.execute("UPDATE settings SET value=? WHERE key='sessions_since'",(str(start-3600),))
        for game,count,seconds in zip(self.games,(2,12,1),(100,80,120)):
            self.store.add_usage({(today,game.id):seconds})
            with self.store.db:
                for i in range(count):record(self.store.db,'game',game.id,start+i*2,start+i*2+1,today)
        self.app.switch_page(1);page=self.app.statistics
        page.period.setCurrentIndex(page.period.findData('today'));page.refresh()
        self.assertEqual(page.sessions_label.text(),'15')
        self.assertEqual(page.chart.day_sessions[today],'15')
        page.chart.resize(800,240);page.chart.grab()
        for rect,day,key,device in page.chart.session_regions:
            expected={'Fixture Alpha':'2','Fixture Beta':'12','Fixture Gamma':'1'}[page.chart.series[key][0]]
            self.assertEqual(page.chart.activity_sessions[day,key,device],expected)
            self.assertIn('Munkamenetek: '+expected,page.chart.tooltip_at(rect.center()))
        self.assertIn('15',page.chart.accessibleDescription())
        self.assertEqual(page.chart.days[today],300)
        self.assertIn('a mért időt',page.chart_hint.text())
        page.category.setCurrentIndex(page.category.currentIndex()+4)
        self.assertEqual(page.chart.days[today],15)
        self.assertEqual(page.chart.axis_format(10),'10')
        self.assertIn('a munkamenetek számát',page.chart_hint.text())
        page.chart.grab()
        heights={page.chart.series[key][0]:rect.height() for rect,day,key,device in page.chart.session_regions}
        self.assertAlmostEqual(heights['Fixture Beta']/heights['Fixture Alpha'],6)
        for rect,day,key,device in page.chart.session_regions:
            self.assertIn('Idő: ',page.chart.tooltip_at(rect.center()))
        page.session_sort.setCurrentIndex(page.session_sort.findData('sessions_desc'))
        self.assertEqual([page.games_table.item(i,5).text() for i in range(3)],['12','2','1'])
        page.session_sort.setCurrentIndex(page.session_sort.findData('sessions_asc'))
        self.assertEqual([page.games_table.item(i,5).text() for i in range(3)],['1','2','12'])
        page.search.setText('Beta');self.assertEqual(page.games_table.rowCount(),1);self.assertIn('12',page.breakdown_note.text())
        page.search.clear();page.session_sort.setCurrentIndex(page.session_sort.findData('sessions_desc'))
        page=self.restart_app();self.assertEqual(page.session_sort.currentData(),'sessions_desc');self.assertEqual(page.sessions_label.text(),'15');self.assertEqual(page.chart_metric,'sessions');self.assertEqual(page.chart.days[today],15)
        page.period.setCurrentIndex(page.period.findData('month'));self.assertEqual(page.sessions_label.text(),'15')
        page.period.setCurrentIndex(page.period.findData('week'))
        output=Path(__file__).resolve().parents[1]/'test-reports'/'measured-counts';output.mkdir(parents=True,exist_ok=True)
        for lang,width,height in [('hu',1280,960),('en',1024,768)]:
            self.app.set_language(lang);page=self.app.statistics;page.refresh();self.app.resize(width,height);self.app.show();self.pump(.05)
            for metric in ('time','sessions'):
                page.category.setCurrentIndex(page.category.findData('all')+(4 if metric=='sessions' else 0))
                self.assertIn('Munkamenetek' if lang=='hu' else 'Sessions',page.category.itemText(7))
                page.scroll.verticalScrollBar().setValue(0);self.pump(.03);self.assertTrue(self.app.grab().save(str(output/f'desktop-{metric}-{lang}.png')))
            page.scroll.ensureWidgetVisible(page.games_table);self.pump(.03);self.assertTrue(self.app.grab().save(str(output/f'desktop-details-{lang}.png')))

    def test_everything_includes_phone_apps_and_split_brave_without_counting_twice(self):
        from gametime.statistics_sync import FORMAT
        from gametime.quota import current_day
        today=current_day(self.app.settings).isoformat();group='ab'*16;phone='12'*16
        settings=replace(self.app.settings,statistics_sync_group=group,statistics_sync_enabled=False)
        self.store.save_settings(settings);self.app.settings=self.app.catalog.settings=settings
        self.assertTrue(self.app.statistics_data.ingest(dict(format=FORMAT,group=group,device=phone,name='Phone',revision=1,started=today,
            rows=[],activity_started=today,activity=[
                [today,'app','android:com.brave.browser','Brave',900],
                [today,'app','android:com.sample.reader','Reader',420],
                [today,'site','example.com','example.com',120],
            ]),group))
        self.app.switch_page(1);page=self.app.statistics
        page.period.setCurrentIndex(page.period.findData('today'));page.refresh()
        self.assertEqual(page.category.currentData(),'all')
        self.assertEqual(page.devices.currentData(),'all')
        self.assertEqual(page.report.total,1320)
        self.assertIn('Phone: ',page.device_time_summary.text())
        self.assertEqual({row[1]:row[4] for row in page.computer_history if row[5]==phone},
                         {'activity:app:android:com.sample.reader':420,'activity:site:example.com':120,
                          'activity:browser:other':780})
        page.category.setCurrentIndex(page.category.findData('apps'))
        self.assertEqual(page.report.total,1320)
        page.category.setCurrentIndex(page.category.findData('websites'))
        self.assertEqual(page.report.total,120)

    def test_overview_excludes_selected_executable_variants_and_restores_history(self):
        from datetime import datetime
        from gametime.focus import app_key
        now=datetime.now().astimezone()
        day=self.app.focus.day(now).isoformat()
        paths=[app_key(r'C:\Apps\reader.exe'),app_key(r'D:\Portable\reader.exe')]
        with self.store.db:
            for path in paths:
                self.store.db.execute('INSERT INTO activity_items VALUES (?,?,?)',('app',path,'Reader'))
                self.store.db.execute('INSERT INTO activity_usage VALUES (?,?,?,?)',(day,'app',path,60))
        self.app.switch_page(1);page=self.app.statistics
        page.period.setCurrentIndex(page.period.findData('today'))
        page.merge_duplicates.setChecked(True);page.refresh()
        self.assertEqual(page.games_table.rowCount(),1)
        self.assertEqual(page.report.total,120)
        page.games_table.selectRow(0)
        self.assertTrue(page.exclude_app_button.isEnabled())
        page.exclude_app_button.click()
        self.assertEqual(page.games_table.rowCount(),0)
        self.assertEqual(page.report.total,0)
        self.assertEqual(set(self.app.focus.settings.excluded_apps),set(paths))
        self.assertIn('Reader',page.exclusion_result.text())
        self.assertEqual(self.store.db.execute('SELECT SUM(seconds) FROM activity_usage').fetchone()[0],120)
        page=self.restart_app()
        self.assertEqual(page.report.total,0)
        self.app.focus.set_app_tracking('reader.exe',True)
        page.refresh()
        self.assertEqual(page.report.total,120)

    def test_overview_identifies_android_and_remote_only_rows_as_read_only(self):
        from gametime.statistics_sync import FORMAT
        from gametime.quota import current_day
        today=current_day(self.app.settings).isoformat();group='ab'*16
        settings=replace(self.app.settings,statistics_sync_group=group,statistics_sync_enabled=False)
        self.store.save_settings(settings);self.app.settings=self.app.catalog.settings=settings
        for device,key,name in [('12'*16,'android:com.sample.reader','Phone reader'),
                                ('34'*16,r'C:\Apps\remote.exe','PC remote')]:
            self.assertTrue(self.app.statistics_data.ingest(dict(format=FORMAT,group=group,device=device,
                name=name,revision=1,started=today,rows=[],activity_started=today,activity=[[today,'app',key,name,60]]),group))
        self.app.switch_page(1);page=self.app.statistics
        page.period.setCurrentIndex(page.period.findData('today'));page.refresh()
        self.assertEqual(page.games_table.rowCount(),2)
        for row in range(2):
            page.games_table.selectRow(row)
            self.assertFalse(page.exclude_app_button.isEnabled())
            self.assertFalse(page.exclusion_hint.isHidden())
        self.assertEqual(self.app.focus.settings.excluded_apps,[])
        self.assertEqual(page.report.total,120)

    def test_everything_retains_phone_websites_without_a_brave_app_row(self):
        from gametime.statistics_sync import FORMAT
        from gametime.quota import current_day
        today=current_day(self.app.settings).isoformat();group='ab'*16;phone='12'*16
        settings=replace(self.app.settings,statistics_sync_group=group,statistics_sync_enabled=False)
        self.store.save_settings(settings);self.app.settings=self.app.catalog.settings=settings
        self.assertTrue(self.app.statistics_data.ingest(dict(format=FORMAT,group=group,device=phone,name='Phone',
            revision=1,started=today,rows=[],activity_started=today,android_apps=[],
            activity=[[today,'site','example.com','example.com',120]]),group))
        self.app.switch_page(1);page=self.app.statistics
        page.period.setCurrentIndex(page.period.findData('today'));page.refresh()
        self.assertEqual(page.category.currentData(),'all')
        self.assertEqual(page.report.total,120)
        self.assertEqual({row[1]:row[4] for row in page.computer_history if row[5]==phone},
                         {'activity:site:example.com':120})
        page.category.setCurrentIndex(page.category.findData('websites'))
        self.assertEqual(page.report.total,120)

    def test_overview_starts_with_everything_and_compact_filters(self):
        page=self.app.statistics; today=date.today().isoformat()
        self.store.add_usage({(today,self.games[0].id):120})
        self.app.switch_page(1)
        self.assertEqual(page.category.currentData(),'all')
        self.assertFalse(hasattr(page,'chart_mode'))
        self.assertEqual(len(page.report.days),7)
        self.assertEqual(page.report.total,120)
        self.assertTrue(page.chart.series)
        key=page._breakdown_keys[0][0]
        self.assertEqual(page.games_table.item(0,0).foreground().color().name(),page.chart.series[key][1])
        self.assertTrue(page.computer_panel.isHidden())
        self.assertTrue(page.computer_legend.isHidden())
        self.assertTrue(page.custom_range.isHidden())
        self.assertTrue(page.games_table.isColumnHidden(1))
        self.assertFalse(page.games_table.isColumnHidden(2))

    def restart_app(self):
        from gametime.qt_ui import App
        service,hub=self.app.service,self.app.hub
        self.app.close(); self.pump(.03)
        self.app=App(self.store,self.base,background=True,service=service,hub=hub)
        self.app.tick_timer.stop(); self.app.switch_page(1); self.pump(.03)
        return self.app.statistics

    def test_overview_choices_survive_restart_without_saving_other_drafts(self):
        from gametime.statistics_sync import FORMAT
        today=date.today().isoformat(); group='ab'*16; laptop='12'*16
        settings=replace(self.app.settings,statistics_sync_group=group,statistics_sync_enabled=False)
        self.store.save_settings(settings); self.app.settings=self.app.catalog.settings=settings
        self.app.statistics_data.ingest(dict(format=FORMAT,group=group,device=laptop,name='Laptop',revision=1,started=today,
                                            rows=[[today,'remote-game','Example','Steam',60]]),group)
        self.app.open_budget(); self.app.schedule_editor.limit.setValue(155)
        page=self.app.statistics; self.app.switch_page(1); page.refresh()
        page.category.setCurrentIndex(page.category.findData('games'))
        page.period.setCurrentIndex(page.period.findData('month'))
        page.devices.setCurrentIndex(page.devices.findData(laptop))
        page.detail_devices.setCurrentIndex(page.detail_devices.findData('local'))
        page.merge_duplicates.setChecked(True)
        self.assertEqual(self.store.settings().limit_seconds,7200)
        self.assertEqual(self.store.settings().statistics_sync_group,group)
        self.assertEqual(self.app.schedule_editor.limit.value(),155)
        self.app.set_language('en'); self.assertTrue(page.merge_duplicates.isChecked())
        page=self.restart_app()
        self.assertEqual(page.category.currentData(),'games'); self.assertEqual(page.period.currentData(),'month')
        self.assertEqual(page.devices.currentData(),laptop); self.assertEqual(page.detail_devices.currentData(),'local')
        self.assertTrue(page.merge_duplicates.isChecked()); self.assertEqual(len(page.report.days),30)
        page.merge_duplicates.setChecked(False); page=self.restart_app(); self.assertFalse(page.merge_duplicates.isChecked())
        self.assertEqual(page.category.currentData(),'games'); self.assertEqual(page.period.currentData(),'month')

    def test_custom_date_range_is_saved_only_after_valid_application(self):
        page=self.app.statistics; self.app.switch_page(1)
        page.period.setCurrentIndex(page.period.findData('custom'))
        page.start.setText('2026-10-01'); page.end.setText('2026-10-06'); page.apply_dates()
        self.assertEqual(self.store.overview_view()['period'],'custom')
        page.start.setText('2026-10-09'); page.end.setText('2026-10-02'); page.apply_dates()
        self.assertFalse(page.error.isHidden()); saved=self.store.overview_view()
        self.assertEqual((saved['custom_start'],saved['custom_end']),('2026-10-01','2026-10-06'))
        page=self.restart_app(); self.assertEqual(page.period.currentData(),'custom')
        self.assertEqual((page.start.text(),page.end.text()),('2026-10-01','2026-10-06'))
        self.assertFalse(page.custom_range.isHidden())

    def test_search_and_selected_day_survive_immediate_close(self):
        page=self.app.statistics; self.app.switch_page(1)
        today=date.today().isoformat(); page.choose_day(today); page.search.setText('Fixture')
        self.assertTrue(page.search_timer.isActive())
        page=self.restart_app()
        self.assertEqual(page.search.text(),'Fixture'); self.assertEqual(page.selected_day,today)
        page.show_period(); page.search.clear(); page=self.restart_app()
        self.assertEqual(page.search.text(),''); self.assertIsNone(page.selected_day)

    def test_relative_period_uses_the_current_day_after_restart(self):
        from unittest.mock import patch
        page=self.app.statistics; self.app.switch_page(1)
        with patch('gametime.qt_statistics.current_day',return_value=date(2026,11,1)):
            page.period.setCurrentIndex(page.period.findData('today'))
            self.assertEqual(page._range,('2026-11-01','2026-11-01'))
        with patch('gametime.qt_statistics.current_day',return_value=date(2026,11,2)):
            page=self.restart_app()
            self.assertEqual(page.period.currentData(),'today')
            self.assertEqual(page._range,('2026-11-02','2026-11-02'))

    def test_unavailable_computer_selection_returns_when_computer_reappears(self):
        from gametime.statistics_sync import FORMAT
        from unittest.mock import patch
        today=date.today().isoformat(); group='ab'*16; laptop='12'*16
        settings=replace(self.app.settings,statistics_sync_group=group,statistics_sync_enabled=False)
        self.store.save_settings(settings); self.app.settings=self.app.catalog.settings=settings
        self.app.statistics_data.ingest(dict(format=FORMAT,group=group,device=laptop,name='Laptop',revision=1,started=today,
                                            rows=[[today,'remote-game','Example','Steam',60]]),group)
        page=self.app.statistics; self.app.switch_page(1); page.refresh()
        page.devices.setCurrentIndex(page.devices.findData(laptop))
        page.detail_devices.setCurrentIndex(page.detail_devices.findData(laptop))
        with patch.object(self.app.statistics_data,'devices',return_value=[]):
            page.refresh(); self.assertEqual(page.devices.currentData(),'all'); self.assertEqual(page.detail_devices.currentData(),'all')
        self.assertEqual(self.store.overview_view()['scope'],laptop)
        page.refresh(); self.assertEqual(page.devices.currentData(),laptop); self.assertEqual(page.detail_devices.currentData(),laptop)
        page.reset_computer_filters(); page.refresh()
        self.assertEqual(page.devices.currentData(),'all'); self.assertEqual(page.detail_devices.currentData(),'all')
        self.assertEqual(self.store.overview_view()['scope'],'all'); self.assertEqual(self.store.overview_view()['detail_scope'],'all')

    def test_view_save_failure_reverts_checkbox_and_reports_problem(self):
        from sqlite3 import OperationalError
        from unittest.mock import patch
        page=self.app.statistics; self.app.switch_page(1)
        with patch.object(self.store,'save_overview_view',side_effect=OperationalError('fixture')):
            page.merge_duplicates.setChecked(True)
        self.assertFalse(page.merge_duplicates.isChecked())
        self.assertFalse(self.store.overview_view()['combine'])
        self.assertEqual(self.app.status_key,'Could not save the overview view. Try again.')

    def test_corrupt_view_settings_fall_back_and_refresh_does_not_rewrite(self):
        from gametime.qt_statistics import StatisticsPage
        from unittest.mock import patch
        with self.store.db:
            self.store.db.execute("INSERT OR REPLACE INTO settings VALUES ('overview_view',?)",('{bad json',))
        page=StatisticsPage(self.app)
        self.assertFalse(page.merge_duplicates.isChecked()); self.assertEqual(page.category.currentData(),'all')
        self.assertEqual(page.period.currentData(),'week'); page.deleteLater()
        with patch.object(self.store,'save_overview_view') as save:
            self.app.statistics.refresh(); self.app.set_language('en'); self.app.statistics.refresh(live=True)
        save.assert_not_called()

    def test_daily_chart_stacks_three_computers_with_small_gaps(self):
        from PySide6.QtCore import QPointF,Qt
        from PySide6.QtTest import QTest
        from gametime.qt_widgets import DailyChart
        today=date.today(); days=[(today-timedelta(days=i)).isoformat() for i in range(6,-1,-1)]
        data={day:{'local':{'game':1200,'app':600,'web':300},
                   'laptop':{'game':600,'app':900,'web':300},
                   'other':{'game':900,'app':300,'web':600}} for day in days}
        totals={day:sum(sum(values.values()) for values in groups.values()) for day,groups in data.items()}
        segments={day:{key:sum(group[key] for group in groups.values()) for key in ('game','app','web')}
                  for day,groups in data.items()}
        series={'game':('Game','#73c7ff'),'app':('Application','#f0ba68'),'web':('Website','#7de5bf')}
        names={'local':'Local','laptop':'Laptop','other':'Other'}
        colors={'local':'#f58fa7','laptop':'#b9a1ff','other':'#74d8db'}
        chart=DailyChart(self.app.t); chart.resize(900,300)
        chart.set_days(totals,None,segments,series,data,names,colors); chart.grab()
        self.assertEqual(len(chart.regions),7); self.assertEqual(len(chart.computer_regions),21)
        for day in days:
            blocks=[(rect,identity) for rect,d,identity in chart.computer_regions if d==day]
            self.assertEqual([identity for rect,identity in blocks],['local','laptop','other'])
            self.assertAlmostEqual(blocks[0][0].left(),blocks[1][0].left())
            self.assertAlmostEqual(blocks[0][0].top()-blocks[1][0].bottom(),3,places=4)
            self.assertAlmostEqual(blocks[1][0].top()-blocks[2][0].bottom(),3,places=4)
            QTest.mouseMove(chart,blocks[1][0].center().toPoint())
            self.assertEqual(chart.toolTip(),'')
            visible_height=sum(rect.height() for rect,identity in blocks)
            self.assertAlmostEqual(blocks[0][0].bottom()-blocks[-1][0].top(),visible_height+6,places=4)
            self.assertAlmostEqual(blocks[0][0].bottom()-blocks[-1][0].top(),
                                   (chart.height()-30-24)*totals[day]/7200,places=4)
        chosen=[]; chart.day_clicked.connect(chosen.append)
        QTest.mouseClick(chart,Qt.LeftButton,pos=chart.computer_regions[1][0].center().toPoint())
        self.assertEqual(chosen,[days[0]])

    def test_default_everything_includes_games_apps_and_sites_once(self):
        from datetime import datetime
        now=datetime.now().astimezone(); day=now.date().isoformat()
        self.store.add_usage({(day,self.games[0].id):60})
        focus=self.app.focus
        focus._credit('app',r'c:\apps\editor.exe','editor.exe',now,now+timedelta(seconds=30),30)
        focus._credit('app',r'c:\brave\brave.exe','brave.exe',now,now+timedelta(seconds=60),60)
        focus._credit('site','example.com','example.com',now,now+timedelta(seconds=40),40)
        self.app.switch_page(1); page=self.app.statistics
        self.assertEqual(page.category.currentData(),'all')
        self.assertEqual(page.report.total,150)
        self.assertEqual({row[2] for row in page.report.games},{self.games[0].source,'Application','Website','Browser'})

    def test_ranking_search_keeps_period_total_and_other_filters(self):
        page=self.app.statistics; today=date.today().isoformat()
        self.store.add_usage({(today,self.games[0].id):120,(today,self.games[1].id):60})
        self.app.switch_page(1); page.search.setText('beta')
        self.assertEqual(page.games_table.rowCount(),1)
        self.assertEqual(page.games_table.item(0,0).text(),'Fixture Beta')
        self.assertEqual(page.report.total,180)
        page.search.setText('missing'); self.assertEqual(page.games_table.rowCount(),0)
        self.assertFalse(page.empty_details.isHidden())
        page.search.clear(); self.assertEqual(page.games_table.rowCount(),2)

    def test_list_combines_names_and_filters_computers_independently(self):
        from gametime.statistics_sync import FORMAT
        today=date.today().isoformat(); group='ab'*16; laptop='12'*16
        self.app.settings=replace(self.app.settings,statistics_sync_group=group)
        self.store.add_usage({(today,self.games[0].id):120})
        snapshot=dict(format=FORMAT,group=group,device=laptop,name='Laptop',revision=1,started=today,
                      rows=[[today,'other-game','  fixture alpha  ','Steam',60],
                            [today,'third-game','Another game','Steam',30]])
        self.app.statistics_data.ingest(snapshot,group); self.app.switch_page(1)
        page=self.app.statistics; page.category.setCurrentIndex(page.category.findData('games'))
        self.assertEqual(page.report.total,210); self.assertEqual(page.games_table.rowCount(),3)
        page.merge_duplicates.setChecked(True)
        self.assertEqual(page.games_table.rowCount(),2)
        self.assertEqual(page.games_table.item(0,3).text(),'00:03:00')
        self.assertEqual(page.games_table.item(0,1).text(),'Több gép')
        self.assertEqual(page.games_table.item(0,4).text(),'85,7%')
        page.detail_devices.setCurrentIndex(page.detail_devices.findData(laptop))
        self.assertEqual(page.scope,'all'); self.assertEqual(page.report.total,210)
        self.assertEqual(page.games_table.rowCount(),2)
        self.assertEqual(page.games_table.item(0,3).text(),'00:01:00')
        self.assertEqual(page.games_table.item(0,4).text(),'66,7%')
        page.search.setText('alpha'); self.assertEqual(page.games_table.rowCount(),1)
        self.assertEqual(page.games_table.item(0,4).text(),'66,7%')
        page.search.clear(); page.detail_devices.setCurrentIndex(page.detail_devices.findData('all'))
        page.merge_duplicates.setChecked(False); self.assertEqual(page.games_table.rowCount(),3)
        page.choose_day(today); self.assertEqual(page.games_table.rowCount(),3)
        self.app.set_language('en')
        self.assertEqual(page.detail_devices.currentData(),'all'); self.assertFalse(page.merge_duplicates.isChecked())
        self.assertEqual(page.merge_duplicates.text(),'Combine matching names')

    def test_each_activity_category_defaults_to_colored_breakdown(self):
        from datetime import datetime,timedelta
        now=datetime.now().astimezone(); focus=self.app.focus
        for kind,key in (('app',r'c:\apps\one.exe'),('app',r'c:\apps\two.exe'),
                         ('site','one.example.com'),('site','two.example.com')):
            focus._credit(kind,key,key,now,now+timedelta(seconds=30),30)
        page=self.app.statistics; self.app.switch_page(1)
        for category in ('apps','websites'):
            page.category.setCurrentIndex(page.category.findData(category))
            self.assertEqual(len(page.chart.series),2)
            self.assertTrue(page.chart.series)
            for row in range(page.games_table.rowCount()):
                key=page._breakdown_keys[row][0]
                self.assertEqual(page.games_table.item(row,0).foreground().color().name(),page.chart.series[key][1])
        self.assertFalse(hasattr(page,'chart_mode'))

    def test_series_colors_are_distinct_and_stable(self):
        from gametime.qt_statistics import StatisticsColors
        for kind in ('computer','game'):
            colors=StatisticsColors(); keys=[f'fixture-{i}' for i in range(64)]
            first=[colors.color(key,kind) for key in keys]
            self.assertEqual(len(set(first)),len(first))
            self.assertGreater(min(colors.difference(a,b)**.5 for i,a in enumerate(first[:5]) for b in first[:i]),25)
            self.assertEqual(first,[colors.color(key,kind) for key in keys])

    def test_updated_application_keeps_daily_chart_color_and_persists_it(self):
        from gametime.qt_statistics import StatisticsColors
        paths=[r'c:\users\fixture\discord\app-1.0\discord.exe',r'c:\users\fixture\discord\app-2.0\discord.exe']
        days=[(date.today()-timedelta(days=1)).isoformat(),date.today().isoformat()]
        with self.store.db:
            for day,path in zip(days,paths):
                self.store.db.execute('INSERT INTO activity_items VALUES (?,?,?)',('app',path,'Discord'))
                self.store.db.execute('INSERT INTO activity_usage VALUES (?,?,?,?)',(day,'app',path,120))
        page=self.app.statistics;page.category.setCurrentIndex(page.category.findData('apps'));page.refresh(live=True)
        keys=['activity:app:'+path for path in paths]
        color=page.chart.series[keys[0]][1]
        self.assertEqual(page.chart.series[keys[1]][1],color)
        self.assertEqual(sum(seconds for day,gid,name,source,seconds,*rest in page.computer_history),240)
        page.colors.color('activity:app:editor.exe','game')
        reopened=StatisticsColors(self.store)
        self.assertEqual(reopened.color(r'activity:app:D:\Apps\Discord\app-3.0\DISCORD.EXE','game'),color)
        self.assertNotEqual(reopened.color('activity:app:editor.exe','game'),color)
        self.assertEqual(reopened.color('activity:site:www.example.com','game'),reopened.color('activity:site:example.com','game'))
        self.assertNotEqual(reopened.color('activity:site:discord.exe','game'),color)

    def test_removed_chart_mode_falls_back_to_activity_breakdown(self):
        # This test replaces the whole widget tree; retire its application-wide
        # draft event filter just as the normal settings rebuild does.
        self.app.budget_editor.drafts.close()
        self.app._build({'statistics_chart_mode':'total'})
        self.assertFalse(hasattr(self.app.statistics,'chart_mode'))

    def test_calendar_draft_waits_for_apply_and_day_selection_can_be_cleared(self):
        page=self.app.statistics; today=date.today(); yesterday=(today-timedelta(days=1)).isoformat()
        self.store.add_usage({(today.isoformat(),self.games[0].id):120,(yesterday,self.games[0].id):60})
        self.app.switch_page(1)
        page.period.setCurrentIndex(page.period.findData('custom'))
        page.start.setText(today.isoformat()); page.end.setText(today.isoformat())
        page.refresh(live=True); self.assertEqual(page.report.total,180)
        self.app.switch_page(0); self.app.switch_page(1); self.assertEqual(page.report.total,180)
        page.apply_dates(); self.assertEqual(page.report.total,120)
        page.choose_day(today.isoformat()); self.assertEqual(page.day_selector.currentData(),today.isoformat())
        page.show_period(); self.assertIsNone(page.selected_day); self.assertIsNone(page.day_selector.currentData())
        page.period.setCurrentIndex(page.period.findData('yesterday'))
        self.assertEqual(page.report.total,60); self.assertEqual(len(page.report.days),1)

    def test_custom_dates_use_themed_calendars_inside_the_window(self):
        from PySide6.QtCore import QPoint,QRect,QDate,Qt
        from PySide6.QtTest import QTest
        from PySide6.QtWidgets import QTableView,QToolButton,QSpinBox,QAbstractSpinBox
        self.app.resize(1000,700); self.app.show(); self.app.switch_page(1)
        page=self.app.statistics; page.period.setCurrentIndex(page.period.findData('custom'))
        page.scroll.ensureWidgetVisible(page.start); self.pump(.1)
        original=page._range
        for field,number in ((page.start,15),(page.end,19)):
            QTest.mouseClick(field,Qt.LeftButton,pos=QPoint(field.width()-12,field.height()//2)); self.pump(.15)
            calendar=field.calendarWidget(); self.assertTrue(calendar.isVisible())
            popup=calendar.window(); bounds=QRect(self.app.mapToGlobal(QPoint()),self.app.size())
            self.assertTrue(bounds.contains(popup.geometry()))
            self.assertIn('#192126',calendar.styleSheet())
            self.assertEqual(calendar.findChild(QToolButton,'qt_calendar_prevmonth').text(),'‹')
            calendar.findChild(QToolButton,'qt_calendar_yearbutton').click(); self.pump(.03)
            year=calendar.findChild(QSpinBox)
            self.assertEqual(year.buttonSymbols(),QAbstractSpinBox.NoButtons)
            self.assertGreater(year.lineEdit().width(),year.fontMetrics().horizontalAdvance(year.text()))
            QTest.keyClick(year,Qt.Key_Return); self.pump(.03)
            view=calendar.findChild(QTableView); model=view.model()
            candidates=[model.index(row,col) for row in range(model.rowCount()) for col in range(model.columnCount())
                        if str(model.data(model.index(row,col)))==str(number)]
            self.assertEqual(len(candidates),1)
            expected=QDate(calendar.yearShown(),calendar.monthShown(),number)
            QTest.mouseClick(view.viewport(),Qt.LeftButton,pos=view.visualRect(candidates[0]).center()); self.pump(.1)
            self.assertEqual(field.date(),expected)
            self.assertEqual(page._range,original)
        page.apply_dates(); self.assertEqual(page._range,(page.start.text(),page.end.text()))
        self.app.set_language('en')
        self.assertEqual(page.start.calendarWidget().locale().name(),'en_GB')

    def test_chart_includes_all_series_without_losing_ranking_or_total(self):
        from gametime.model import Game
        page=self.app.statistics; day=date.today().isoformat()
        games=[Game('extra:'+str(i),'Extra '+str(i),'Steam',str(self.base/('extra'+str(i)))) for i in range(9)]
        self.store.upsert(games); self.store.add_usage({(day,game.id):60*(i+1) for i,game in enumerate(games)})
        self.app.switch_page(1)
        self.assertEqual(len(page.chart.series),9)
        self.assertEqual(sum(page.chart.segments[day].values()),page.report.total)
        self.assertEqual(len(page.report.games),9); self.assertEqual(page.games_table.rowCount(),9)
        self.assertEqual(page.chart.days[day],page.report.total)
        page.chart.resize(800,240); page.chart.grab()
        self.assertEqual(len([region for region,d,key in page.chart.segment_regions if d==day]),9)
        region=next(region for region,d,identity in page.chart.computer_regions if d==day and identity=='local')
        from PySide6.QtTest import QTest
        QTest.mouseMove(page.chart,region.center().toPoint())
        self.assertEqual(page.chart.toolTip(),'')
        for row in range(page.games_table.rowCount()):
            key=page._breakdown_keys[row][0]
            self.assertEqual(page.games_table.item(row,0).foreground().color().name(),page.chart.series[key][1])

    def test_local_activity_filter_and_language_preserve_dates_and_view(self):
        page=self.app.statistics; self.app.switch_page(1)
        page.preset(30); page.category.setCurrentIndex(page.category.findData('apps'))
        self.assertEqual(page.scope,'all'); self.assertFalse(page.devices.isEnabled())
        page.choose_day(date.today().isoformat())
        state=(page.start.text(),page.end.text(),page.selected_day,page.period.currentData())
        self.app.set_language('en')
        self.assertEqual((page.start.text(),page.end.text(),page.selected_day,page.period.currentData()),state)
        self.assertFalse(hasattr(page,'chart_mode'))
        page.category.setCurrentIndex(page.category.findData('games'))
        self.assertEqual(page.scope,'all')

    def test_focus_view_does_not_rebuild_hidden_activity_history(self):
        from unittest.mock import patch
        page=self.app.focus_page
        with patch.object(self.app.focus,'usage') as usage,patch.object(self.app.focus,'history') as history:
            page.refresh(force=True)
            for _ in range(4): page.refresh()
            usage.assert_not_called(); history.assert_not_called()

    def test_library_keeps_games_open_and_launchers_collapsed_by_default(self):
        self.assertNotIn(3,self.app.nav)
        self.assertFalse(self.app.clients_toggle.isChecked())
        self.assertTrue(self.app.clients_page.isHidden())
        self.store.save_client_cache([])
        self.app.clients_toggle.click()
        self.assertFalse(self.app.clients_page.isHidden())
        self.assertEqual(self.app.pages.currentIndex(),0)
        self.assertTrue(self.app.nav[0].isChecked())
        self.app.clients_toggle.click()
        self.assertTrue(self.app.clients_page.isHidden())
        self.assertEqual(self.app.pages.currentIndex(),0)

    def test_visible_blacklist_add_remove_keeps_the_running_timer(self):
        from unittest.mock import patch
        page=self.app.focus_page
        self.app.focus.start(100); remaining=self.app.focus.remaining
        page.url_input.setText('https://example.com/private/path'); page.add_url()
        self.assertEqual(page.block_lists['site'].count(),1)
        self.assertTrue(self.app.focus.restricting)
        self.assertEqual(self.app.focus.remaining,remaining)
        page.block_lists['site'].setCurrentRow(0); page.remove_rule_button.click()
        self.assertEqual(self.app.focus.settings.block_sites,[])
        self.assertEqual(page.block_lists['site'].count(),0)

    def test_websites_are_available_in_statistics(self):
        from datetime import datetime
        from gametime.tracker import Sample
        now=datetime.now().astimezone(); focus=self.app.focus
        for second in range(3): focus.tick(Sample(now+timedelta(seconds=second),second,r'C:\Brave\brave.exe','2:1'),'example.com')
        self.app.switch_page(1); self.app.statistics.category.setCurrentIndex(self.app.statistics.category.findData('websites'))
        self.assertEqual(self.app.statistics.report.total,2)
