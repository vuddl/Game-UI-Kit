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
        # Below both: one line per base component (here btn_claim and tab) under a heading.
        self.assertEqual(board.size, (400 * 2 + 12, 600 + 28 + 22 * 3 + 12))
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

class SameShapeTests(unittest.TestCase):
    """AS73-style Lobby, 2026-12-09: panels, buttons and plates sharing one frame are one component."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.kit = Path(temp.name) / 'kit'
        path = self.kit / 'style/concepts/lobby__approved.png'
        path.parent.mkdir(parents=True)
        from PIL import ImageDraw
        img = Image.new('RGB', (900, 500), '#101418')
        draw = ImageDraw.Draw(img)

        def frame(x, y, w, h, border='#12e5f2', cut=12):
            pts = [(x + cut, y), (x + w - 1, y), (x + w - 1, y + h - 1 - cut), (x + w - 1 - cut, y + h - 1),
                   (x, y + h - 1), (x, y + cut)]
            draw.polygon(pts, fill='#1c2930', outline=border)
            draw.line(pts + [pts[0]], fill=border, width=3)
        frame(20, 20, 300, 80)                      # profile plate
        frame(400, 20, 200, 70)                     # currency plate
        frame(20, 380, 240, 90)                     # nav button
        frame(600, 380, 280, 90, border='#ff4040')  # play: same frame, red
        draw.ellipse([700, 150, 800, 250], outline='#12e5f2', width=3)   # a round badge: another shape
        img.save(path)

    def run_table(self, components):
        draft = self.kit / 'draft.json'
        draft.write_text(json.dumps({'components': components}), encoding='utf-8')
        return workflow.families(self.kit, 'lobby', draft)

    SEPARATE = {'profile_plate': {'role': 'panel', 'placements': [{'box': [20, 20, 300, 80]}]},
                'currency_plate': {'role': 'currency', 'placements': [{'box': [400, 20, 200, 70]}]},
                'button_navigation': {'role': 'button', 'placements': [{'box': [20, 380, 240, 90]}]},
                'badge_round': {'role': 'badge', 'placements': [{'box': [700, 150, 101, 101]}]}}

    def test_same_frame_listed_as_separate_components_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.run_table(self.SEPARATE)
        message = str(caught.exception)
        self.assertIn('SAME_SHAPE', message)
        self.assertIn('button_navigation ~ currency_plate', message)
        self.assertNotIn('badge_round', message)
        self.assertFalse((self.kit / 'briefs/mockup/components.json').exists())

    def test_one_base_with_sizes_and_a_colour_variant(self):
        merged = {'frame_dark': {'role': 'frame', 'stretchable': {'axes': 'xy'}, 'placements': [
                      {'box': [20, 20, 300, 80], 'label': 'profile'}, {'box': [400, 20, 200, 70], 'label': 'gold'},
                      {'box': [20, 380, 240, 90], 'label': 'shop'}]},
                  'frame_red': {'role': 'frame', 'variant_of': 'frame_dark', 'stretchable': {'axes': 'xy'},
                                'colors': [['#12e5f2', '#ff4040']], 'placements': [{'box': [600, 380, 280, 90], 'label': 'play'}]},
                  'badge_round': self.SEPARATE['badge_round']}
        result = self.run_table(merged)
        self.assertEqual(result['same_shape'], [])
        self.assertEqual(result['families'], {'frame_dark': ['frame_red']})

    def test_sizes_need_stretchable_and_a_reason_keeps_shapes_apart(self):
        sized = {'frame_dark': {'role': 'frame', 'placements': [{'box': [20, 20, 300, 80]}, {'box': [400, 20, 200, 70]}]}}
        with self.assertRaisesRegex(ValueError, 'stretchable'):
            self.run_table(sized)
        apart = json.loads(json.dumps(self.SEPARATE))
        apart['profile_plate']['not_same_as'] = {'currency_plate': 'khác', 'button_navigation': 'khác'}
        apart['currency_plate']['not_same_as'] = {'button_navigation': 'viền kép'}
        self.assertEqual(self.run_table(apart)['same_shape'], [])


class GroupingRuleTests(SameShapeTests):
    """Neither too split nor too merged: role and build first, then sizes and variants."""

    def test_same_role_must_merge_but_other_roles_are_asked(self):
        same_role = {'btn_a': {'role': 'button', 'placements': [{'box': [20, 20, 300, 80]}]},
                     'btn_b': {'role': 'button', 'placements': [{'box': [20, 380, 240, 90]}]}}
        with self.assertRaisesRegex(ValueError, r'^SAME_SHAPE: .*btn_a ~ btn_b'):
            self.run_table(same_role)
        with self.assertRaisesRegex(ValueError, r'^UNSURE_SAME_SHAPE: .*hỏi MỘT câu ngắn'):
            self.run_table(self.SEPARATE)
        self.assertTrue((self.kit / 'preview/components/lobby__candidates.png').is_file())

    def test_solid_button_is_not_a_variant_of_an_outlined_frame(self):
        from PIL import ImageDraw
        path = self.kit / 'style/concepts/lobby__approved.png'
        img = Image.open(path).convert('RGB')
        ImageDraw.Draw(img).rectangle([600, 380, 879, 469], fill='#ff3030')   # Play: solid red face
        img.save(path)
        table = {'frame_dark': {'role': 'frame', 'stretchable': {'axes': 'xy'}, 'placements': [
                     {'box': [20, 20, 300, 80]}, {'box': [400, 20, 200, 70]}, {'box': [20, 380, 240, 90]}]},
                 'frame_red': {'role': 'frame', 'variant_of': 'frame_dark', 'stretchable': {'axes': 'xy'},
                               'colors': [['#12e5f2', '#ff3030']], 'placements': [{'box': [600, 380, 280, 90]}]}}
        with self.assertRaisesRegex(ValueError, 'VARIANT_STRUCTURE: .*frame_red ~ frame_dark'):
            self.run_table(table)
        table['button_play'] = {'role': 'button', 'placements': table.pop('frame_red')['placements']}
        self.assertEqual(self.run_table(table)['families'], {})

    def test_small_controls_are_components_with_state_variants(self):
        spec = self.kit / 'briefs/mockup/functions/lobby.json'
        spec.parent.mkdir(parents=True)
        spec.write_text(json.dumps({'elements': [{'id': 'mode', 'function': 'x', 'control': 'select-one'}]}), encoding='utf-8')
        table = {'badge_round': self.SEPARATE['badge_round']}
        with self.assertRaisesRegex(ValueError, r'MISSING_CONTROL: .*mode \(radio\)'):
            self.run_table(table)
        table['radio'] = {'role': 'radio', 'placements': [{'box': [300, 200, 40, 40]}]}
        table['radio_selected'] = {'role': 'radio', 'variant_of': 'radio', 'state': 'selected',
                                   'colors': [['#c8d0d4', '#12e5f2']], 'placements': [{'box': [300, 260, 40, 40]}]}
        self.assertEqual(self.run_table(table)['families'], {'radio': ['radio_selected']})


if __name__ == '__main__':
    unittest.main()
