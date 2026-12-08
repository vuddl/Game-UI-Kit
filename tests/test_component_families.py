"""Mockup names each demo's components and their colour variants in one kit-wide table."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'game-ui-kit/scripts'))
import workflow


def comp(role, box, **extra):
    return {'role': role, 'placements': [{'box': box}], **extra}


class ComponentFamilyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.kit = Path(temp.name) / 'kit'
        for screen in ('shop', 'home'):
            path = self.kit / f'style/concepts/{screen}__approved.png'
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new('RGB', (400, 600), '#336699').save(path)

    def draft(self, components):
        path = self.kit / 'draft.json'
        path.write_text(json.dumps({'components': components}), encoding='utf-8')
        return path

    def table(self):
        return json.loads((self.kit / 'briefs/mockup/components.json').read_text(encoding='utf-8'))['components']

    def test_board_labels_bases_and_variants(self):
        result = workflow.families(self.kit, 'shop', self.draft({
            'btn_claim': comp('button', [20, 500, 160, 60]),
            'btn_buy': comp('button', [220, 500, 160, 60], variant_of='btn_claim',
                            colors=[['#f5a623', '#3fae3a']]),
            'tab': comp('tab', [20, 40, 100, 40]),
            'tab_selected': comp('tab', [130, 40, 100, 40], variant_of='tab', state='selected',
                                 colors=[['#7b4fd6', '#f2b632']])}))
        self.assertEqual(result['families'], {'btn_claim': ['btn_buy'], 'tab': ['tab_selected']})
        with Image.open(self.kit / result['board']) as board:
            board = board.convert('RGB')
        # The untouched demo on the left, the labelled copy on the right: labels never hide the demo.
        self.assertEqual(board.size, (400 * 2 + 12, 600 + 28))
        demo = Image.open(self.kit / 'style/concepts/shop__approved.png').convert('RGB')
        self.assertEqual(board.crop((0, 28, 400, 628)).tobytes(), demo.tobytes())
        self.assertNotEqual(board.getpixel((412 + 20, 28 + 530)), (0x33, 0x66, 0x99))  # a box was drawn
        self.assertEqual(self.table()['btn_buy']['placements'], [{'box': [220, 500, 160, 60], 'screen': 'shop'}])

    def test_other_screens_keep_their_placements(self):
        workflow.families(self.kit, 'shop', self.draft({'btn_claim': comp('button', [20, 500, 160, 60])}))
        workflow.families(self.kit, 'home', self.draft({
            'btn_claim': comp('button', [100, 300, 160, 60]),
            'btn_play': comp('button', [100, 400, 160, 60], variant_of='btn_claim', colors=[['#f5a623', '#4fa3ff']])}))
        screens = [p['screen'] for p in self.table()['btn_claim']['placements']]
        self.assertEqual(screens, ['shop', 'home'])
        # Redoing shop replaces only shop's placements.
        workflow.families(self.kit, 'shop', self.draft({'btn_claim': comp('button', [30, 510, 160, 60])}))
        self.assertEqual(self.table()['btn_claim']['placements'],
                         [{'box': [100, 300, 160, 60], 'screen': 'home'}, {'box': [30, 510, 160, 60], 'screen': 'shop'}])

    def test_broken_tables_are_rejected_and_not_written(self):
        cases = {
            'unknown base': {'a': comp('button', [0, 0, 10, 10], variant_of='nope', colors=[['#000000', '#ffffff']])},
            'variant of variant': {
                'a': comp('button', [0, 0, 10, 10]),
                'b': comp('button', [0, 0, 10, 10], variant_of='a', colors=[['#000000', '#ffffff']]),
                'c': comp('button', [0, 0, 10, 10], variant_of='b', colors=[['#000000', '#ffffff']])},
            'role mismatch': {
                'a': comp('button', [0, 0, 10, 10]),
                'b': comp('tab', [0, 0, 10, 10], variant_of='a', colors=[['#000000', '#ffffff']])},
            'no colors': {'a': comp('button', [0, 0, 10, 10]), 'b': comp('button', [0, 0, 10, 10], variant_of='a')},
            'bad colour': {'a': comp('button', [0, 0, 10, 10]),
                           'b': comp('button', [0, 0, 10, 10], variant_of='a', colors=[['red', '#ffffff']])},
            'colors on base': {'a': comp('button', [0, 0, 10, 10], colors=[['#000000', '#ffffff']])},
            'box outside': {'a': comp('button', [350, 0, 100, 10])},
            'bad id': {'Btn A': comp('button', [0, 0, 10, 10])},
        }
        for name, components in cases.items():
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    workflow.families(self.kit, 'shop', self.draft(components))
                self.assertFalse((self.kit / 'briefs/mockup/components.json').exists())

    def test_no_board_before_approval_or_on_a_draft(self):
        draft_image = self.kit / 'style/concepts/bag__concept_1.png'
        Image.new('RGB', (300, 300), 'white').save(draft_image)
        draft = self.draft({'slot': comp('slot', [10, 10, 80, 80])})
        with self.assertRaisesRegex(ValueError, 'demo đã chốt'):
            workflow.families(self.kit, 'bag', draft, image=draft_image)
        with self.assertRaisesRegex(ValueError, 'chưa chốt demo'):
            workflow.families(self.kit, 'bag', draft)
        self.assertFalse((self.kit / 'briefs/mockup/components.json').exists())
        self.assertFalse((self.kit / 'preview/components/bag.png').exists())

    def test_board_of_a_replaced_approval_is_stale_until_measured_again(self):
        workflow.families(self.kit, 'shop', self.draft({'btn_claim': comp('button', [20, 500, 160, 60])}))
        workflow.families(self.kit, 'shop')  # a redraw on the same approved image is fine
        measured = json.loads((self.kit / 'briefs/mockup/components.json').read_text(encoding='utf-8'))['measured_on']
        self.assertEqual(measured['shop']['image'], 'style/concepts/shop__approved.png')
        # A design change is approved again: the old boxes no longer describe the image.
        Image.new('RGB', (400, 600), '#aa3344').save(self.kit / 'style/concepts/shop__approved.png')
        with self.assertRaisesRegex(ValueError, 'STALE_BOARD'):
            workflow.families(self.kit, 'shop')
        workflow.families(self.kit, 'shop', self.draft({'btn_claim': comp('button', [30, 480, 160, 60])}))
        workflow.families(self.kit, 'shop')
        # A screen never measured has no board to redraw.
        with self.assertRaisesRegex(ValueError, 'STALE_BOARD'):
            workflow.families(self.kit, 'home')

    def test_documented(self):
        skill = (ROOT / 'game-ui-kit/SKILL.md').read_text(encoding='utf-8')
        mockup = (ROOT / 'game-ui-kit/references/mockup.md').read_text(encoding='utf-8')
        self.assertIn('Make no component table or board for a draft', skill)
        self.assertIn('Then, once, name the approved demo', skill)
        self.assertIn('**Sửa bảng component**', skill)
        self.assertIn('waiting for demo action menu <screen>', skill)
        self.assertIn('never the Chốt/Sửa demo review', skill)
        self.assertNotIn('on the draft image', skill)
        self.assertIn('never copy boxes from an earlier draft', mockup)
        self.assertIn('## Components and variants', mockup)
        self.assertIn('"variant_of"', mockup)

if __name__ == '__main__':
    unittest.main()
