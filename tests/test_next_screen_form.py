"""The mockup "next screens" form opens empty: nothing from the round before is ticked or filled in."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'game-ui-kit/scripts'))
import ask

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


if __name__ == '__main__':
    unittest.main()
