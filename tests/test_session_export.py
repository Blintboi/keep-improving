"""Large visit histories must not repeat catalog work for every export day."""
from datetime import datetime,timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from gametime.store import Store
from gametime.model import Game,Catalog
from gametime.budget_sessions import local_counts


class SessionExportTests(unittest.TestCase):
    def test_repeated_visits_resolve_once_and_next_export_observes_exclusions(self):
        with tempfile.TemporaryDirectory() as folder:
            store=Store(Path(folder)/'usage.db')
            try:
                settings=store.settings();game=Game('fixture:g','Fixture','Steam',r'C:\fixture\game')
                store.upsert([game]);path=r'C:\fixture\game\play.exe';other=r'C:\fixture\other.exe'
                today=datetime.now().astimezone().replace(hour=0,minute=0,second=0,microsecond=0)
                rows=[]
                for offset in range(8):
                    day=today-timedelta(days=offset)
                    for visit in range(100):
                        start=(day+timedelta(minutes=visit*2+1)).timestamp()
                        rows.extend((kind,key,start,start+30,str(day.date())) for kind,key in [('app',path),('app',other)])
                with store.db:store.db.executemany('INSERT INTO activity_sessions VALUES (?,?,?,?,?)',rows)
                members=[{'kind':'category','value':'games'}];original=Catalog.resolve
                with patch.object(Catalog,'resolve',autospec=True,side_effect=original) as resolve:
                    counts=local_counts(store,settings,'shared-games',members,0)
                    self.assertEqual(list(counts.values()),[100]*8)
                    self.assertEqual(resolve.call_count,2)
                    with store.db:store.db.execute('INSERT INTO overrides VALUES (?,0)',(game.id,))
                    self.assertEqual(list(local_counts(store,settings,'shared-games',members,0).values()),[0]*8)
                    self.assertEqual(resolve.call_count,4)
            finally:store.close()


if __name__=='__main__':unittest.main()
