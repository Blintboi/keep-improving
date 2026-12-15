"""Epic fallback names in current scans and profiles created before the fix."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QLineEdit,QListWidget,QPushButton
import test_budget_drafts as drafts
from gametime.discovery import Discovery,preserve_unreadable
from gametime.model import Game,Settings
from gametime.store import Store
from gametime.statistics_sync import game_key
from gametime.wellbeing import target

APP='1234abcd'*4
GID='epic:'+APP


class EpicTitles(unittest.TestCase):
    def test_scan_prefers_real_titles_and_does_not_replace_them_with_codes(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)/'DownInBermuda'
            root.mkdir()
            dat=root.parent/'LauncherInstalled.dat'
            record={'InstallLocation':str(root),'AppName':APP}
            dat.write_text(json.dumps({'InstallationList':[record]}))
            scan=Discovery(Settings(),[],[folder],dat,platforms=False,ubisoft=False,riot=False)
            hint=scan.scan_launchers()[0]
            self.assertEqual((hint.id,hint.name),(GID,'Down in Bermuda'))
            item=root.parent/'one.item'
            for display in [None,'',APP,'  ']:
                item.write_text(json.dumps(dict(record,DisplayName=display)))
                self.assertEqual(scan.scan_launchers()[0].name,hint.name)
            item.write_text(json.dumps(dict(record,DisplayName='Official Title')))
            official=scan.scan_launchers()[0]
            self.assertEqual(official.name,'Official Title')
            item.unlink()
            self.assertEqual(preserve_unreadable(scan.scan_launchers(),[official],[])[0].name,official.name)
            item.write_text(json.dumps(dict(record,DisplayName=hint.name)))
            self.assertEqual(preserve_unreadable(scan.scan_launchers(),[official],[])[0].name,hint.name)

    def test_retired_games_survive_upgrade_with_original_identity_and_history(self):
        with TemporaryDirectory() as folder:
            file=Path(folder)/'old.db'
            db=Store(file)
            try:
                with db.db:
                    db.db.execute('INSERT INTO games VALUES (?,?,?,?,?,0)',(GID,APP,'Epic',r'E:\TerraScape','LauncherInstalled.dat'))
                    db.db.execute('INSERT INTO usage VALUES (?,?,?)',('2026-01-03',GID,77))
                    db.db.execute('INSERT INTO overrides VALUES (?,0)',(GID,))
                db.upsert([Game('epic:original','Real Title','Epic',r'E:\Different'),
                           Game('local:custom',APP,'Games',r'E:\Personal')])
            finally:db.close()
            for _ in range(2):
                db=Store(file)
                try:
                    games={g.id:g for g in db.games()}
                    self.assertEqual(games[GID].name,'TerraScape')
                    self.assertFalse(games[GID].installed)
                    self.assertEqual(games['epic:original'].name,'Real Title')
                    self.assertEqual(games['local:custom'].name,APP)
                    self.assertEqual(db.overrides()[GID],False)
                    day,gid,name,source,seconds=db.history('2026-01-01','2026-01-31')[0]
                    self.assertEqual((game_key(gid,name,source),name,seconds),(GID,'TerraScape',77))
                finally:db.close()


class GamePicker(unittest.TestCase):
    setUpClass=classmethod(drafts.BudgetDraftTests.setUpClass.__func__)
    setUp=drafts.BudgetDraftTests.setUp
    tearDown=drafts.BudgetDraftTests.tearDown
    pump=drafts.BudgetDraftTests.pump
    restart=drafts.BudgetDraftTests.restart

    def test_removed_game_in_unlock_picker_and_cover(self):
        app=self.app
        self.store.upsert([Game(GID,'Down in Bermuda','Epic',r'E:\DownInBermuda',installed=False)])
        app.open_budget(member=target('site','locked.example'))
        editor=app.budget_editor
        key=editor.current
        editor.unlock.new(2)
        window=next(w for w in app.findChildren(QDialog) if w.isVisible())
        items=window.findChildren(QListWidget)
        source=next(w for w in items if w.accessibleName()==app.t('Budget members'))
        game=next(source.item(i) for i in range(source.count()) if source.item(i).data(Qt.UserRole)==target('game',GID))
        self.assertIn('Down in Bermuda',game.text())
        self.assertIn(app.t('Removed game'),game.text())
        self.assertNotIn(APP,game.toolTip())
        self.assertIn('Epic',game.toolTip())
        search=next(f for f in window.findChildren(QLineEdit) if f.placeholderText()==app.t('Search…'))
        for term in ('unrelated','bermuda','DownInBermuda'):
            search.setText(term)
            self.assertEqual(game.isHidden(),term=='unrelated')
        game.setCheckState(Qt.Checked)
        chosen=next(w for w in items if w.accessibleName()==app.t('Selected budget members'))
        self.assertEqual(chosen.item(0).text(),game.text())
        next(b for b in window.findChildren(QPushButton) if b.text()==app.t('Use selection')).click()
        self.assertTrue(app.save_budgets())
        self.restart()
        self.assertEqual(self.app.settings.budget_unlocks[key]['conditions'][0]['members'],[target('game',GID)])
        from gametime.budget_unlock import locked
        from datetime import datetime
        status=locked(self.app,key,datetime.now().astimezone())
        self.assertIn('Down in Bermuda',status)
        self.assertNotIn(APP,status)
