"""Reproducible simulation tests; no network, player data or deployed service."""
import tempfile
from pathlib import Path
import unittest
from bot_world import connect, initialize, advance, summary, validate_catalog, profiles

START=1_798_000_000

class WorldTests(unittest.TestCase):
    def test_population_restart_batch_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'synthetic.sqlite'
            con=connect(path);initialize(con,'test-seed',START)
            before=con.execute('SELECT id,nickname,archetype,build_index,progress FROM bots ORDER BY id').fetchall()
            self.assertEqual(len(before),1000)
            self.assertEqual(len(set(row['nickname'] for row in before)),1000)
            self.assertTrue(all(row['nickname'].startswith('BOT: ') for row in before))
            validate_catalog(con)
            self.assertEqual(advance(con,START-1),{'matches':0,'deferred':0,'clock_rollback':True})
            other=connect();initialize(other,'test-seed',START)
            for days in range(1,8):
                now=START+days*86400
                for _ in range(8):
                    a,b=advance(con,now),advance(other,now)
                    self.assertEqual(a,b);self.assertLessEqual(a['matches'],200)
                con.close();con=connect(path);initialize(con,'test-seed',START)
            # Same inputs, persisted/reopened database vs continuous execution.
            self.assertEqual([tuple(x) for x in con.execute('SELECT * FROM bots ORDER BY id')],
                             [tuple(x) for x in other.execute('SELECT * FROM bots ORDER BY id')])
            self.assertEqual([tuple(x) for x in con.execute('SELECT * FROM world_matches ORDER BY id')],
                             [tuple(x) for x in other.execute('SELECT * FROM world_matches ORDER BY id')])
            out=summary(con);self.assertEqual(out['n'],1000);self.assertGreater(out['matches'],1000)
            self.assertEqual(out['wins'],out['matches']);self.assertEqual(out['losses'],out['matches'])
            self.assertTrue(1<=out['lo']<=out['hi']<=125)
            self.assertEqual(con.execute('SELECT COUNT(*) FROM world_matches WHERE a=b OR winner NOT IN (a,b)').fetchone()[0],0)
            validate_catalog(con)
            self.assertTrue(any(row['build_index']>before[row['id']-1]['build_index'] for row in con.execute('SELECT * FROM bots')))
            self.assertEqual([row['nickname'] for row in con.execute('SELECT * FROM bots ORDER BY id')], [row['nickname'] for row in before])
            with self.assertRaises(ValueError): initialize(con,'other-seed',START)
            con.close();other.close()

    def test_no_double_settlement_at_same_clock_and_limit(self):
        con=connect();initialize(con,'small',START,30)
        now=START+86400
        for _ in range(100):
            result=advance(con,now,5)
            if not result['matches'] and not result['deferred']:break
        snapshot=summary(con)
        self.assertEqual(advance(con,now,5)['matches'],0)
        self.assertEqual(snapshot,summary(con))
        self.assertEqual(advance(con,now-1,5)['clock_rollback'],True)
        self.assertEqual(snapshot,summary(con))
        with self.assertRaises(ValueError):advance(con,now,201)
        con.close()

if __name__=='__main__':unittest.main()
