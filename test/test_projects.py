"""The order of the projects: the one you wrote to last comes first. python3 test/test_projects.py"""
import os, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../app')); import panel as P
with tempfile.TemporaryDirectory() as home:
    P.UBUNTU_HOME = home
    for i, name in enumerate(('older', 'newer')):
        os.makedirs(f'{home}/projects/{name}/.git'); os.utime(f'{home}/projects/{name}', (1000 + i, 1000 + i))
    assert list(P.read_projects()) == ['newer', 'older'], 'no database: newest folder first'
    os.makedirs(f'{home}/.t3/userdata'); db = sqlite3.connect(f'{home}/.t3/userdata/statev2.sqlite')
    db.execute('create table projection_projects (project_id, title, workspace_root, created_at, deleted_at, archived_at)')
    db.executemany('insert into projection_projects values (?,?,?,?,?,?)', [
        (1, 'a-quiet', '/a', '2026-01-01', None, None), (2, 'b-old-but-used', '/b', '2026-01-01', None, None),
        (3, 'c-brand-new', '/c', '2026-03-01', None, None), (4, 'gone', '/d', '2026-09-01', '2026-09-02', None), (5, 'archived', '/e', '2026-09-01', None, '2026-09-02')]); db.commit()
    assert list(P.read_projects()) == ['a-quiet', 'b-old-but-used', 'c-brand-new'], 'T3 without threads we understand: by name'
    db.execute('create table projection_threads (project_id, latest_user_message_at)')
    db.executemany('insert into projection_threads values (?,?)', [(1, None), (2, '2026-02-01'), (2, '2026-04-01')]); db.commit(); db.close()
    assert P.read_projects() == {'b-old-but-used': '/b', 'c-brand-new': '/c', 'a-quiet': '/a'} and list(P.read_projects())[0] == 'b-old-but-used'
print('PASS most recent projects first')
