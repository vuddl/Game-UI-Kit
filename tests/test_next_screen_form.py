"""The mockup "next screens" form opens empty: nothing from the round before is ticked or filled in."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'game-ui-kit/scripts'))
import ask
import workflow

OLD = {'screens': {'value': [{'choice': 'map_selection', 'label': 'Map Selection', 'note': 'làm lại cho tôi màn này',
                              'ads': {'placement': 'none'}}]},
       'common': {'value': 'dựa vào reference'}}


class NextScreenFormTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.kit = Path(temp.name) / 'kit'
        (self.kit / '.gui').mkdir(parents=True)
        (self.kit / 'briefs/mockup').mkdir(parents=True)
        (self.kit / 'briefs/wireframe').mkdir(parents=True)
        self.command('mockup')

    def command(self, name):
        (self.kit / '.gui/state.json').write_text(json.dumps({'current': name}), encoding='utf-8')

    def record(self, relative, submitted=True):
        out = self.kit / relative
        value = {'form': 'full', 'answers': OLD}
        if submitted:
            value['submitted'] = '2026-12-08T10:07:00+00:00'
        out.write_text(json.dumps(value), encoding='utf-8')
        return out

    def test_previous_round_is_not_prefilled(self):
        out = self.record('briefs/mockup/full.json')
        self.assertEqual(ask.starting_answers('full', self.kit, out), {})
        self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['answers'], OLD)  # the record is kept

    def test_unsent_draft_is_restored(self):
        out = self.record('briefs/mockup/full.json')
        draft = ask.draft_path(self.kit, out)
        draft.parent.mkdir(parents=True, exist_ok=True)
        mine = {'screens': {'value': [{'choice': 'operator', 'label': 'Operator'}]}}
        draft.write_text(json.dumps({'answers': mine}), encoding='utf-8')
        later = out.stat().st_mtime + 5
        os.utime(draft, (later, later))
        self.assertEqual(ask.starting_answers('full', self.kit, out), mine)

    def test_other_forms_keep_their_answers(self):
        out = self.record('briefs/mockup/_new.json')
        self.assertEqual(ask.starting_answers('mockup', self.kit, out), OLD)
        self.command('wireframe')
        out = self.record('briefs/wireframe/full.json')
        self.assertEqual(ask.starting_answers('full', self.kit, out), OLD)


class ScreenStatusTests(unittest.TestCase):
    """Locked screens show green, screens with a draft purple, the rest plain."""

    def test_status_of_each_screen(self):
        from PIL import Image
        import workflow
        with tempfile.TemporaryDirectory() as folder:
            kit = Path(folder)
            (kit / 'briefs/mockup').mkdir(parents=True)
            (kit / 'style/concepts').mkdir(parents=True)
            (kit / 'briefs/project_screens.json').write_text(json.dumps({'screens': [
                {'screen': 'lobby', 'label': 'Lobby'}, {'screen': 'shop', 'label': 'Shop'},
                {'screen': 'armory', 'label': 'Armory'}, {'screen': 'settings', 'label': 'Settings'}]}), encoding='utf-8')
            (kit / 'briefs/mockup/demos.json').write_text(json.dumps({'screens': [
                {'screen': 'lobby', 'approved_demo': 'style/concepts/lobby__approved.png', 'drafts': ['x']},
                {'screen': 'shop', 'drafts': ['style/concepts/shop__concept_1.png']}]}), encoding='utf-8')
            Image.new('RGB', (4, 4)).save(kit / 'style/concepts/armory__concept_1.png')   # not in the register yet
            status = {o['value']: o['status'] for o in workflow.project_screens(kit)}
        self.assertEqual(status, {'lobby': 'đã chốt', 'shop': 'đang sửa', 'armory': 'đang sửa', 'settings': 'chưa làm'})

    def test_form_colours_names_by_status(self):
        html = (ROOT / 'game-ui-kit/forms/form.html').read_text(encoding='utf-8')
        for piece in ('"đã chốt": " st-done"', '"đang sửa": " st-doing"', '.opt .name.st-done{color:var(--done)',
                      '.opt .name.st-doing{color:var(--doing)', '--done:#5fd38a;--doing:#c79bff'):
            self.assertIn(piece, html)


class AddedScreenTests(unittest.TestCase):
    """AS73, 2026-12-10: seven screens the user added reached Figma but not the screen list of the next form."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.kit = Path(temp.name) / 'kit'
        (self.kit / '.gui').mkdir(parents=True)
        (self.kit / 'briefs/mockup').mkdir(parents=True)
        (self.kit / '.gui/state.json').write_text(json.dumps({'current': 'mockup'}), encoding='utf-8')
        (self.kit / 'briefs/project_screens.json').write_text(json.dumps({
            'scope': 'survey', 'screen_count': 1,
            'screens': [{'screen': 'lobby', 'label': 'Lobby', 'group': 'Startup & Lobby',
                         'cases': [{'case': 'default', 'path': 'captures/lobby/default.png'}]}]}), encoding='utf-8')
        self.picture = Path(temp.name) / 'Gloves Upgrade.png'
        from PIL import Image
        Image.new('RGB', (64, 36), '#405060').save(self.picture)

    def offered(self):
        form = ask.load_form('full', self.kit)
        question = next(q for q in form['questions'] if q['id'] == 'screens')
        return form, [o['value'] for o in question['options']]

    def test_a_picture_in_captures_reaches_the_form(self):
        # The user, or a chat that only updated Figma, put the picture in the kit but not in the list.
        folder = self.kit / 'captures/scoreboard_solo'
        folder.mkdir(parents=True)
        (folder / 'solo.png').write_bytes(self.picture.read_bytes())
        form, values = self.offered()
        self.assertIn('scoreboard_solo', values)
        self.assertEqual(form['added_screens'], ['scoreboard_solo'])
        record = json.loads((self.kit / 'briefs/project_screens.json').read_text(encoding='utf-8'))
        self.assertEqual(record['scope'], 'survey')  # the rest of the survey stays
        self.assertEqual(record['screens'][1]['cases'][0]['path'], 'captures/scoreboard_solo/solo.png')
        self.assertEqual(self.offered()[0]['added_screens'], [])  # once is enough

    def test_add_screen_records_picture_list_and_figma_card(self):
        result = workflow.add_screen(self.kit, 'operator_gloves', self.picture, 'Gloves Upgrade', 'Operator')
        self.assertEqual(result['row']['cases'][0]['path'], 'captures/operator_gloves/gloves_upgrade.png')
        self.assertEqual((self.kit / 'captures/operator_gloves/gloves_upgrade.png').read_bytes(), self.picture.read_bytes())
        self.assertIn('operator_gloves', self.offered()[1])
        with self.assertRaises(ValueError):
            workflow.add_screen(self.kit, 'operator_gloves', node_id='12:3')
        workflow.add_screen(self.kit, 'operator_gloves', node_id='12:3', url='https://www.figma.com/design/X?node-id=12-3')
        rows = json.loads((self.kit / 'briefs/project_screens.json').read_text(encoding='utf-8'))['screens']
        gloves = next(r for r in rows if r['screen'] == 'operator_gloves')
        self.assertEqual(gloves['figma']['node_id'], '12:3')
        self.assertEqual(len(gloves['cases']), 1)
        with self.assertRaises(ValueError):
            workflow.add_screen(self.kit, 'boots')  # a new screen needs its picture

    def test_an_open_form_picks_up_new_screens(self):
        import threading
        import urllib.request
        server = ask.FormServer(self.kit, ask.load_form('full', self.kit), self.kit / 'briefs/mockup/full.json', {})
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/options'
            before = json.loads(urllib.request.urlopen(url).read())['options']['screens']
            self.assertNotIn('victory_effect', [o['value'] for o in before])
            workflow.add_screen(self.kit, 'victory_effect', self.picture, 'Victory Effect', 'Result')
            after = json.loads(urllib.request.urlopen(url).read())['options']['screens']
            self.assertIn('victory_effect', [o['value'] for o in after])
        finally:
            server.shutdown()
            server.server_close()
        page = (ROOT / 'game-ui-kit/forms/form.html').read_text(encoding='utf-8')
        self.assertIn('fetch("/options")', page)
        self.assertIn('active.tagName === "TEXTAREA"', page)  # never redrawn under the user's typing
        skill = (ROOT / 'game-ui-kit/SKILL.md').read_text(encoding='utf-8')
        proto = (ROOT / 'game-ui-kit/references/prototype.md').read_text(encoding='utf-8')
        self.assertIn('workflow.py add-screen', skill)
        self.assertIn('**Screens the user adds.**', proto)


if __name__ == '__main__':
    unittest.main()

class SurveyCoverageTests(unittest.TestCase):
    """AS73 setup, 2026-12-08: the survey played the menus and missed upgrades, previews, scoreboards and win effects."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.project = root / 'game'
        self.kit = root / 'kit'
        files = ['Assets/Scripts/Game/UI/Lobby/CharacterPlane.cs', 'Assets/Scripts/Game/UI/Framework/UIBaseWindow.cs',
                 'Assets/Prefabs/UI/InGame/InGame/TopSoloContainer.prefab', 'Assets/Prefabs/UI/InGame/InGame/GameWinMove.prefab',
                 'Assets/Plugins/Some/UI/Vendor.cs', 'Assets/Scripts/Game/Gameplay/Gun.cs']
        for name in files:
            (self.project / name).parent.mkdir(parents=True, exist_ok=True)
            (self.project / name).write_text('// test', encoding='utf-8')
        (self.project / 'ProjectSettings').mkdir()
        (self.project / 'ProjectSettings/EditorBuildSettings.asset').write_text(
            'EditorBuildSettings:\n  m_Scenes:\n  - enabled: 1\n    path: Assets/Scene/Start.unity\n'
            '  - enabled: 0\n    path: Assets/Scene/Old.unity\n', encoding='utf-8')
        (self.kit / '.gui').mkdir(parents=True)
        workflow.write(self.kit / 'briefs/setup.json', {'project_workflow': {'input_mode': 'prototype',
                                                                             'project_path': str(self.project)}})
        (self.kit / 'captures/lobby').mkdir(parents=True)
        (self.kit / 'captures/lobby/default.png').write_bytes(b'png')
        workflow.write(self.kit / 'briefs/project_screens.json', {'scope': 'all', 'screens': [
            {'screen': 'lobby', 'label': 'Lobby', 'sources': ['Assets/Scene/Start.unity'],
             'cases': [{'case': 'default', 'status': 'captured', 'path': 'captures/lobby/default.png'}]}]})

    def done(self):
        import contextlib, io
        import state
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            state.cmd_begin(self.kit, 'setup')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = state.cmd_done(self.kit)
        return code, json.loads(out.getvalue().strip().splitlines()[-1])

    def test_setup_is_not_done_while_screens_from_the_source_are_unexplained(self):
        code, report = self.done()
        self.assertEqual((code, report['status']), (4, 'SURVEY_GAPS'))  # the project was never listed
        found = workflow.screen_sources(self.kit)
        listed = workflow.read(self.kit / 'briefs/screen_sources.json')['ui_files']
        self.assertEqual(found['files'], 5)
        self.assertIn('Assets/Prefabs/UI/InGame/InGame/TopSoloContainer.prefab', listed)
        self.assertNotIn('Assets/Scene/Old.unity', listed)
        self.assertNotIn('Assets/Plugins/Some/UI/Vendor.cs', listed)
        self.assertNotIn('Assets/Scripts/Game/Gameplay/Gun.cs', listed)
        report = workflow.coverage(self.kit)
        self.assertEqual((report['status'], report['unplaced_count']), ('GAPS', 4))
        # Each file goes to a screen or is set aside with a reason; each screen is captured or explained.
        record = workflow.read(self.kit / 'briefs/project_screens.json')
        record['not_screens'] = [{'pattern': 'Assets/Scripts/Game/UI/Framework/', 'reason': 'khung UI dùng chung'}]
        record['screens'] += [
            {'screen': 'operator_gloves', 'sources': ['Assets/Scripts/Game/UI/Lobby/CharacterPlane.cs'],
             'cases': [{'case': 'upgrade', 'status': 'blocked'}]},
            {'screen': 'scoreboard_solo', 'sources': ['Assets/Prefabs/UI/InGame/InGame/Top*Container.prefab'], 'cases': []},
            {'screen': 'victory_effect', 'sources': ['Assets/Prefabs/UI/InGame/InGame/GameWinMove.prefab'],
             'cases': [{'case': 'default', 'status': 'captured', 'path': 'captures/victory_effect/default.png'}]}]
        workflow.write(self.kit / 'briefs/project_screens.json', record)
        report = workflow.coverage(self.kit)
        self.assertEqual(report['unplaced_count'], 0)
        self.assertEqual(report['gap_count'], 3, report['gaps'])  # unexplained case, no case, missing picture
        record['screens'][1]['cases'][0]['reason'] = 'cần mua đủ tiền; không sửa save'
        record['screens'][2]['cases'] = [{'case': 'default', 'status': 'source-only', 'reason': 'chỉ hiện trong trận Solo'}]
        (self.kit / 'captures/victory_effect').mkdir(parents=True)
        (self.kit / 'captures/victory_effect/default.png').write_bytes(b'png')
        workflow.write(self.kit / 'briefs/project_screens.json', record)
        report = workflow.coverage(self.kit)
        self.assertEqual(report['status'], 'COMPLETE', report['gaps'])
        self.assertEqual((report['captured_screens'], report['pictures']), (2, 2))
        self.assertEqual([r['screen'] for r in report['not_captured']], ['operator_gloves', 'scoreboard_solo'])
        self.assertEqual(self.done()[1]['status'], 'DONE')
        skill = (ROOT / 'game-ui-kit/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('workflow.py screen-sources', skill)
        self.assertIn('SURVEY_GAPS', skill)

class FigmaCommentTests(unittest.TestCase):
    """AS73, 2026-12-10: screens sat inside one wrapper frame, so Figma pinned every comment to the wrapper
    and the comments stayed behind when the screens moved."""

    def test_a_screen_frame_inside_another_frame_is_refused(self):
        import subprocess
        from PIL import Image
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        kit = Path(temp.name) / 'kit'
        url = 'https://www.figma.com/design/TEST/Game'
        workflow.write(kit / 'briefs/setup.json', {'project_workflow': {'figma_url': url}})
        picture = Path(temp.name) / 'lobby.png'
        Image.new('RGB', (40, 30), '#304050').save(picture)
        item = workflow.approve(kit, 'lobby', picture, 'Lobby', 'Startup', 'chốt')
        with self.assertRaisesRegex(ValueError, 'NESTED_FRAME'):
            workflow.mark_synced(kit, 'approved', 'lobby', item['sha256'], '10:108', url, 'FRAME')
        done = workflow.mark_synced(kit, 'approved', 'lobby', item['sha256'], '49:156', url, 'SECTION')
        self.assertEqual(done['parent_type'], 'SECTION')
        script = ROOT / 'game-ui-kit/scripts/workflow.py'
        bare = subprocess.run([sys.executable, '-X', 'utf8', str(script), 'mark-synced', str(kit), '--key', 'lobby',
                               '--sha256', item['sha256'], '--node-id', '49:156', '--url', url],
                              capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(bare.returncode, 0)
        self.assertIn('--parent-type', bare.stdout + bare.stderr)
        proto = (ROOT / 'game-ui-kit/references/prototype.md').read_text(encoding='utf-8')
        for phrase in ('**Build the file so comments stay on their screen.**', '**Converting an older file**',
                       'replace the image fill in its existing frame', '--parent-type SECTION'):
            self.assertIn(phrase, proto)

    def test_the_sync_is_read_back_before_it_is_recorded(self):
        # "case này đâu? sao trên figma vẫn là bản cũ??", an old card left behind,
        # and "max 3 màn 1 dòng mà, sao 2 màn mà đã xuống dòng rồi".
        from PIL import Image, ImageDraw
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        kit = root / 'kit'
        url = 'https://www.figma.com/design/TEST/Game'
        workflow.write(kit / 'briefs/setup.json', {'project_workflow': {'figma_url': url}})
        items = {}
        for i, key in enumerate(('operator', 'operator_owned', 'operator_gloves', 'operator_boots')):
            picture = root / f'{key}.png'
            img = Image.new('RGB', (192, 108), (40 + 40 * i, 60, 80))
            ImageDraw.Draw(img).rectangle([20, 20, 60 + 20 * i, 80], fill='#f0c020')
            img.save(picture)
            items[key] = workflow.approve(kit, key, picture, key.title(), 'Operator', 'chốt')
        def frame(key, n, x, y, **extra):
            return {'id': f'1:{n}', 'key': key, 'group': 'Operator', 'x': x, 'y': y, 'w': 192, 'h': 108,
                    'parent_type': 'SECTION', **extra}
        good = [frame('operator', 1, 0, 0), frame('operator_owned', 2, 240, 0), frame('operator_gloves', 3, 480, 0),
                frame('operator_boots', 4, 0, 160)]
        layout = root / 'layout.json'
        def run(frames):
            workflow.write(layout, {'frames': frames})
            return workflow.figma_check(kit, layout)
        self.assertEqual(run(good)['status'], 'PASS')
        early = [good[0], good[1], dict(good[2], x=0, y=160), dict(good[3], x=240, y=160)]
        self.assertIn('xuống dòng', ' '.join(run(early)['problems']))
        stale = good + [frame('operator_old', 9, 240, 160, name='Operator (old)')]
        self.assertIn('Operator (old)', ' '.join(run(stale)['problems']))
        self.assertEqual(run(good[:3] + [frame('operator_boots', 4, 0, 160), frame('operator_old', 9, 240, 160, keep='có comment, chờ người dùng kéo')])['status'], 'PASS')
        # The picture read back from Figma must be the approved one.
        old = root / 'figma_old.png'
        Image.new('RGB', (384, 216), (200, 30, 30)).save(old)
        with self.assertRaisesRegex(ValueError, 'FIGMA_STALE'):
            workflow.mark_synced(kit, 'approved', 'operator_gloves', items['operator_gloves']['sha256'], '1:3', url, 'SECTION', old)
        fresh = root / 'figma_fresh.png'
        Image.open(root / 'operator_gloves.png').resize((384, 216)).save(fresh)
        run(early)
        with self.assertRaisesRegex(ValueError, 'FIGMA_LAYOUT'):
            workflow.mark_synced(kit, 'approved', 'operator_gloves', items['operator_gloves']['sha256'], '1:3', url, 'SECTION', fresh)
        run(good)
        done = workflow.mark_synced(kit, 'approved', 'operator_gloves', items['operator_gloves']['sha256'], '1:3', url, 'SECTION', fresh)
        self.assertEqual(done['remote_status'], 'verified')
        self.assertNotIn('states', workflow.read(kit / 'briefs/mockup/figma_check.json'))

class FirstRunTests(unittest.TestCase):
    """AS73, first chats on the enforced skill (2026-12-10 evening): removed screens came back, Codex patched the
    installed skill to hide them, the old nested Figma cards failed every check, and the form was 57 rows long."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.kit = self.root / 'kit'
        (self.kit / '.gui').mkdir(parents=True)
        (self.kit / '.gui/state.json').write_text(json.dumps({'current': 'mockup', 'runs': {}}), encoding='utf-8')
        workflow.write(self.kit / 'briefs/project_screens.json', {'screens': [
            {'screen': s, 'label': s.title(), 'group': g} for s, g in
            (('lobby', 'Lobby'), ('operator_gloves', 'Operator'), ('operator_boots', 'Operator'), ('armory', 'Armory'))]})

    def offered(self, question='screens'):
        form = ask.load_form('full', self.kit)
        return [o['value'] for o in next(q for q in form['questions'] if q['id'] == question)['options']]

    def test_removed_screens_stay_removed(self):
        # The file Codex made by itself in AS73 keeps working.
        workflow.write(self.kit / 'briefs/mockup/excluded_screens.json',
                       {'screens': ['operator_gloves'], 'evidence': 'mấy cái này xóa đi, không cần demo nữa'})
        self.assertNotIn('operator_gloves', self.offered())
        workflow.exclude_screens(self.kit, ['operator_boots'], 'không cần demo nữa')
        self.assertEqual(self.offered(), ['lobby', 'armory'])
        (self.kit / 'captures/operator_boots').mkdir(parents=True)
        (self.kit / 'captures/operator_boots/max.png').write_bytes(b'png')
        self.assertNotIn('operator_boots', self.offered())  # its pictures do not bring it back
        record = workflow.read(self.kit / 'briefs/mockup/excluded_screens.json')
        self.assertEqual(len(record['history']), 2)
        self.assertNotIn('states', record)
        workflow.exclude_screens(self.kit, ['operator_gloves'], 'làm lại găng tay', restore=True)
        self.assertIn('operator_gloves', self.offered())
        with self.assertRaises(ValueError):
            workflow.exclude_screens(self.kit, ['lobby'], '')
        # Several at once from the form.
        self.assertIn('remove_screens', [q['id'] for q in ask.load_form('full', self.kit)['questions']])
        record = ask.apply_answers('full', self.kit, {'screens': {'value': [{'choice': 'armory'}]},
                                                     'remove_screens': {'value': [{'choice': 'lobby'}, {'choice': 'operator_gloves'}]}})
        self.assertEqual(record['excluded_screens'], ['lobby', 'operator_gloves'])
        self.assertEqual(self.offered(), ['armory'])

    def test_a_screen_on_an_approved_frame_is_marked(self):
        workflow.write(self.kit / 'briefs/mockup/functions/operator_gloves.json', {'shares_frame_with': 'armory'})
        form = ask.load_form('full', self.kit)
        gloves = next(o for o in form['questions'][0]['options'] if o['value'] == 'operator_gloves')
        self.assertEqual(gloves['status'], 'trùng khung')
        page = (ROOT / 'game-ui-kit/forms/form.html').read_text(encoding='utf-8')
        for phrase in ('const FOLDED = ["đã chốt", "trùng khung"];', 'màn đã chốt / trùng khung', 'q.collapsed'):
            self.assertIn(phrase, page)

    def test_old_nested_cards_are_exempt_once_the_user_says_so(self):
        from PIL import Image
        url = 'https://www.figma.com/design/TEST/Game'
        workflow.write(self.kit / 'briefs/setup.json', {'project_workflow': {'figma_url': url}})
        for key in ('lobby', 'operator'):
            picture = self.root / f'{key}.png'
            Image.new('RGB', (40, 30), '#405060').save(picture)
            workflow.approve(self.kit, key, picture, key.title(), 'Main', 'chốt')
        frames = [{'id': '10:1', 'key': 'lobby', 'group': 'Main', 'x': 0, 'y': 0, 'w': 192, 'h': 108, 'parent_type': 'FRAME'},
                  {'id': '20:1', 'key': 'operator', 'group': 'Main', 'x': 0, 'y': 400, 'w': 192, 'h': 108, 'parent_type': 'SECTION'}]
        layout = self.root / 'layout.json'
        workflow.write(layout, {'frames': frames})
        self.assertEqual(workflow.figma_check(self.kit, layout)['status'], 'FAIL')
        with self.assertRaises(ValueError):
            workflow.figma_legacy(self.kit, ['10:1'], '')
        workflow.figma_legacy(self.kit, ['10:1'], 'chưa tách file cũ, để sau')
        result = workflow.figma_check(self.kit, layout)
        self.assertEqual(result['status'], 'PASS', result['problems'])
        self.assertIn('1 khung cũ', result['exempt'])

    def test_an_edited_skill_copy_is_reported(self):
        import contextlib, io, shutil
        import state
        self.assertEqual(workflow.integrity()['status'], 'OK', 'run: workflow.py integrity . --write')
        copy = self.root / 'skill'
        shutil.copytree(ROOT / 'game-ui-kit', copy, ignore=shutil.ignore_patterns('__pycache__'))
        self.assertEqual(workflow.integrity(root=copy)['status'], 'OK')
        target = copy / 'scripts/workflow.py'
        target.write_text(target.read_text(encoding='utf-8') + '\n# patched by a chat\n', encoding='utf-8')
        self.assertEqual(workflow.integrity(root=copy)['changed'], ['scripts/workflow.py'])
        with patch.object(workflow, 'SKILL_ROOT', copy):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                state.cmd_begin(self.kit, 'export')
        self.assertIn('SKILL_MODIFIED', out.getvalue())
        skill = (ROOT / 'game-ui-kit/SKILL.md').read_text(encoding='utf-8')
        self.assertIn("**Never edit the skill's own files**", skill)
        self.assertIn('workflow.py exclude-screens', skill)

