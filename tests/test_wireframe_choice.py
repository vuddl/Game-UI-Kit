"""A chosen wireframe variant carries into Mockup, survives sprite assembly and gates export."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / 'game-ui-kit/scripts'
sys.path.insert(0, str(SCRIPTS))
import ask
import state
import workflow


def layout(title):
    return {'size': [1080, 1920], 'title': title,
            'items': [{'wf': 'title', 'text': title, 'x': 540, 'y': 300, 'w': 800, 'h': 120, 'anchor': 'center'}]}


class WireframeChoiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.kit = Path(self.temp.name) / 'kit'
        self.save('briefs/setup.json', {'size': [1080, 1920], 'orientation': 'portrait'})
        for stem in ('home__v1', 'home__v2', 'shop'):
            self.save(f'mockups/{stem}.json', layout(stem))
            path = self.kit / f'preview/wireframes/{stem}.png'
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGB', (54, 96), 'white').save(path)

    def save(self, relative, value):
        path = self.kit / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding='utf-8')

    def uikit(self, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / 'uikit.py'), *args], capture_output=True, text=True)

    def prefilled(self):
        return [source['path'] for source in ask.defaults_for('kit:wireframes', self.kit)]

    def test_mockup_form_offers_every_variant_until_one_is_chosen(self):
        self.assertEqual(self.prefilled(), ['preview/wireframes/home__v1.png', 'preview/wireframes/home__v2.png',
                                            'preview/wireframes/shop.png'])
        self.assertEqual(self.uikit('choose', str(self.kit), 'home', 'v2').returncode, 0)
        self.assertEqual(self.prefilled(), ['preview/wireframes/home__v2.png', 'preview/wireframes/shop.png'])

    def test_confirmed_wireframe_survives_sprite_assembly_and_is_not_a_layout(self):
        self.uikit('choose', str(self.kit), 'home', 'v2')
        result = self.uikit('confirm', str(self.kit), 'wireframe')
        self.assertEqual(result.returncode, 0, result.stderr)
        kept = self.kit / 'mockups/wireframes/home__v2.json'
        original = (self.kit / 'mockups/home__v2.json').read_bytes()
        self.assertEqual(kept.read_bytes(), original)
        # Sprite assembly rewrites the chosen layout; the confirmed wireframe stays.
        self.save('mockups/home__v2.json', dict(layout('assembled'), background='#123456'))
        self.assertEqual(kept.read_bytes(), original)
        plan = self.uikit('mockup', str(self.kit), '--plan')
        self.assertIn('3 mockups across 2 screens', plan.stdout)

    def test_export_tools_name_undecided_and_unconfirmed_screens(self):
        undecided = self.uikit('unity', str(self.kit))
        self.assertIn('NOT_CHOSEN', undecided.stdout + undecided.stderr)
        unconfirmed = self.uikit('unity', str(self.kit), '--screen', 'shop')
        self.assertIn('NOT_CONFIRMED', unconfirmed.stdout + unconfirmed.stderr)


class SkillInstructionTests(unittest.TestCase):
    def test_skill_documents_the_choice_confirmation_and_export_layouts(self):
        text = (SCRIPTS.parent / 'SKILL.md').read_text(encoding='utf-8')
        for phrase in ('uikit.py choose ui_art/<kit> <screen> <variant>', 'uikit.py confirm ui_art/<kit> wireframe',
                       'uikit.py confirm ui_art/<kit> <screen>', 'Never run `choose` or `confirm` to get past that',
                       'Production assembles one layout per approved demo', 'never ask whether to do one screen or several'):
            self.assertIn(phrase, text)
        # the mockup step no longer asks one screen / several screens; the wireframe scope menu keeps its two forms
        self.assertEqual(text.count('Làm 1 màn · Chi tiết hơn'), 1)


class ApprovalBriefTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.kit = Path(self.temp.name) / 'kit'
        workflow.write(self.kit / 'briefs/setup.json', {'size': [1080, 1920], 'orientation': 'portrait'})
        self.image = Path(self.temp.name) / 'shop.png'
        Image.new('RGBA', (40, 30), (31, 71, 121, 255)).save(self.image)

    def summary(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            state.cmd_summary(self.kit)
        return json.loads(output.getvalue())['mockup']

    def test_approval_marks_its_own_entry_in_a_brief_for_several_screens(self):
        workflow.write(self.kit / 'briefs/mockup/home.json',
                       {'screens': [{'screen': 'home', 'label': 'Home'}, {'screen': 'shop', 'label': 'Shop'}]})
        workflow.approve(self.kit, 'home', self.image, 'Home', 'Main', 'Synthetic test approval')
        brief = workflow.read(self.kit / 'briefs/mockup/home.json', {})
        self.assertNotIn('approved_concept', brief)
        self.assertEqual(brief['screens'][0]['approved_concept'], 'style/concepts/home__approved.png')
        self.assertNotIn('approved_concept', brief['screens'][1])
        self.assertEqual(self.summary()['screens'][0]['approved_concept'],
                         {'Home': 'style/concepts/home__approved.png'})

    def test_approval_of_a_screen_without_a_brief_gets_its_own(self):
        workflow.approve(self.kit, 'shop', self.image, 'Shop', 'Main', 'Synthetic test approval')
        brief = workflow.read(self.kit / 'briefs/mockup/shop.json', {})
        self.assertEqual(brief['approved_concept'], 'style/concepts/shop__approved.png')


if __name__ == '__main__':
    unittest.main()
