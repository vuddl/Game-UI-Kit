"""Mockup self-checks every demo draft before the user sees it (AS73 defects, 2026-12-08)."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'game-ui-kit/scripts'))
import demo_check
import workflow

GOOD_VISUAL = {k: {'pass': True, 'note': 'ok'} for k in ('corners', 'borders', 'seams', 'font', 'clean')}


class KitCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.kit = Path(temp.name) / 'kit'
        (self.kit / 'briefs').mkdir(parents=True)
        (self.kit / 'style/concepts').mkdir(parents=True)
        (self.kit / 'briefs/setup.json').write_text(json.dumps({
            'size': [960, 540], 'layout_guides': {'grid': 4, 'margins': dict.fromkeys(
                ('left', 'top', 'right', 'bottom'), 40)}}), encoding='utf-8')
        spec = self.write('functions.json', {'sources': ['Assets/MapSelection.cs'], 'elements': [
            {'id': 'mode', 'function': 'chọn chế độ chơi', 'control': 'select-one'},
            {'id': 'gold', 'function': 'số vàng', 'control': 'currency'},
            {'id': 'gem', 'function': 'số kim cương', 'control': 'currency'},
            {'id': 'reward', 'function': 'tiến độ thưởng', 'control': 'progress'}]})
        demo_check.functions(self.kit, 'map', spec)

    def write(self, name, value):
        path = self.kit / name
        path.write_text(json.dumps(value), encoding='utf-8')
        return path

    def image(self, name, size=(960, 540), boxes=()):
        img = Image.new('RGB', size, '#202028')
        draw = ImageDraw.Draw(img)
        for i, (x, y, w, h) in enumerate(boxes):
            draw.rectangle([x, y, x + w - 1, y + h - 1], fill=('#c03040', '#e0e0e0', '#3070c0', '#c0a030')[i % 4])
        path = self.kit / 'style/concepts' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)
        return path

    GOOD = [{'id': 'mode', 'box': [40, 40, 300, 460]}, {'id': 'gold', 'box': [700, 40, 100, 30], 'value': '12,500'},
            {'id': 'gem', 'box': [820, 40, 100, 30], 'value': '340'},
            {'id': 'reward', 'box': [400, 460, 520, 40], 'value': '12/30'}]

    def run_check(self, elements, image=None, **extra):
        image = image or self.image('map__concept_1.png', boxes=[e['box'] for e in elements])
        spec = self.write('elements.json', {'elements': elements, 'visual': GOOD_VISUAL, **extra})
        return demo_check.check(self.kit, 'map', str(image), spec, extra.get('base'))

    def failed(self, result):
        return {f['check'] for f in result['failures']}



class DemoCheckTests(KitCase):
    def test_good_draft_passes_and_status_tracks_bytes(self):
        result = self.run_check(self.GOOD)
        self.assertEqual(result['status'], 'PASS', result['failures'])
        self.assertTrue((self.kit / result['sheet']).is_file())
        draft = self.kit / result['draft']
        self.assertEqual(demo_check.status(self.kit, str(draft))['status'], 'PASS')
        Image.new('RGB', (960, 540)).save(draft)
        self.assertEqual(demo_check.status(self.kit, str(draft))['status'], 'STALE')

    def test_shrunk_image_and_wrong_margins_fail(self):
        # AS73 Map Selection: normalising shrank the screen, so margins grew past the 40 px setup.
        small = self.image('map__concept_2.png', size=(900, 506))
        self.assertIn('size', self.failed(self.run_check(self.GOOD, small)))
        wide = [dict(e, box=[e['box'][0] + 20, *e['box'][1:]]) if e['id'] == 'mode' else e for e in self.GOOD]
        result = self.run_check(wide)
        self.assertIn('margin', self.failed(result))
        self.assertIn('left 60', json.dumps(result['failures']))

    def test_missing_currency_and_zero_progress_fail(self):
        elements = [e for e in self.GOOD if e['id'] != 'gem']
        elements = [dict(e, value='0/30') if e['id'] == 'reward' else e for e in elements]
        result = self.run_check(elements)
        self.assertEqual(self.failed(result), {'missing', 'value'})
        self.assertIn('gem', json.dumps(result['failures'], ensure_ascii=False))

    def test_visual_items_must_be_looked_at(self):
        spec = self.write('elements.json', {'elements': self.GOOD, 'visual': {'corners': {'pass': False, 'note': 'bo góc'}}})
        image = self.image('map__concept_3.png', boxes=[e['box'] for e in self.GOOD])
        result = demo_check.check(self.kit, 'map', str(image), spec)
        self.assertEqual(self.failed(result), {'corners', 'borders', 'seams', 'font', 'clean'})

    def test_no_function_list_fails(self):
        (self.kit / 'briefs/mockup/functions/map.json').unlink()
        self.assertIn('functions', self.failed(self.run_check(self.GOOD)))

    def test_function_list_rejects_unknown_control(self):
        spec = self.write('bad.json', {'sources': ['x'], 'elements': [{'id': 'mode', 'function': 'x', 'control': 'big-tab'}]})
        with self.assertRaises(ValueError):
            demo_check.functions(self.kit, 'map', spec)

    def test_revision_must_keep_the_base_outside_changed_regions(self):
        boxes = [e['box'] for e in self.GOOD]
        base = self.image('map__concept_1.png', boxes=boxes)
        demo_check.base(self.kit, 'map', str(base), 'bản người dùng chọn')
        self.assertEqual(demo_check.base(self.kit, 'map')['base']['image'], 'style/concepts/map__concept_1.png')
        patched = Image.open(base).convert('RGB')
        ImageDraw.Draw(patched).rectangle([700, 40, 799, 69], fill='#ffffff')
        local = self.kit / 'style/concepts/map__concept_1_revision_1.png'
        patched.save(local)
        result = self.run_check(self.GOOD, local, base=str(base), changed=[{'box': [700, 40, 100, 30], 'request': 'đổi màu vàng'}])
        self.assertEqual(result['status'], 'PASS', result['failures'])
        # A whole-screen regeneration changes everything: drift.
        regen = Image.open(base).convert('RGB').resize((940, 529)).resize((960, 540))
        regen.paste((40, 40, 60), (0, 0, 960, 540))
        redo = self.kit / 'style/concepts/map__concept_1_revision_2.png'
        regen.save(redo)
        result = self.run_check(self.GOOD, redo, base=str(base), changed=[[700, 40, 100, 30]])
        self.assertIn('drift', self.failed(result))

    def test_anchor_margin_mismatch_is_a_note(self):
        approved = self.kit / 'style/concepts/lobby__approved.png'
        approved.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (960, 540)).save(approved)
        self.write('briefs/mockup/demos.json', {'screens': [{'screen': 'lobby', 'approved_sha256': 'x'}]})
        self.write('briefs/mockup/components.json', {
            'components': {'card': {'role': 'panel', 'placements': [{'screen': 'lobby', 'box': [60, 40, 856, 448]}]}},
            'measured_on': {'lobby': {'image': 'style/concepts/lobby__approved.png', 'sha256': 'x'}}})
        result = self.run_check(self.GOOD)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual([n['check'] for n in result['notes']], ['anchor_margin'])


class OwnedScreenTests(KitCase):
    """AS73 Operator/Owned, 2026-12-09: scope, shared parts, repeats, art detail and locked rules."""

    def approve_lobby(self):
        img = Image.new('RGB', (960, 540), '#202028')
        draw = ImageDraw.Draw(img)
        draw.rectangle([40, 40, 99, 89], fill='#888890')
        draw.polygon([(55, 65), (80, 50), (80, 80)], fill='#ffffff')
        for name in ('lobby', 'map'):
            path = self.kit / f'style/concepts/{name}__approved.png'
            img.save(path)
        self.write('briefs/mockup/components.json', {
            'components': {'back_control': {'role': 'button', 'placements': [
                {'screen': 'lobby', 'box': [40, 40, 60, 50]}, {'screen': 'map', 'box': [40, 40, 60, 50]}]}},
            'measured_on': {s: {'image': f'style/concepts/{s}__approved.png', 'sha256': 'x'} for s in ('lobby', 'map')}})
        return img

    def check_screen(self, img, elements, **extra):
        path = self.kit / 'style/concepts/operator__concept_1.png'
        img.save(path)
        layout = elements + [{'id': 'content', 'box': [40, 40, 880, 460]}]  # spans the margins
        spec = self.write('elements.json', {'elements': layout, 'visual': GOOD_VISUAL, **extra})
        return demo_check.check(self.kit, 'operator', str(path), spec, extra.get('base'))

    def operator_spec(self):
        demo_check.functions(self.kit, 'operator', self.write('f.json', {'sources': ['x'], 'elements': [
            {'id': 'back', 'function': 'quay lại', 'control': 'button'}]}))

    def test_shared_part_must_be_the_locked_copy(self):
        lobby = self.approve_lobby()
        self.operator_spec()
        back = {'id': 'back', 'box': [40, 40, 60, 50]}
        self.assertIn('shared', self.failed(self.check_screen(lobby, [back])))
        result = self.check_screen(lobby, [dict(back, locked='back_control')])
        self.assertEqual(result['status'], 'PASS', result['failures'])
        redrawn = lobby.copy()
        ImageDraw.Draw(redrawn).rectangle([40, 40, 99, 89], fill='#c03040')
        self.assertIn('locked', self.failed(self.check_screen(redrawn, [dict(back, locked='back_control')])))
        resized = dict(back, box=[40, 40, 72, 60], locked='back_control')
        self.assertIn('locked', self.failed(self.check_screen(lobby, [resized])))

    def test_sibling_portraits_share_framing(self):
        self.operator_spec()
        img = Image.new('RGB', (960, 540))
        cards = [{'id': 'back', 'box': [40, 40, 60, 50]},
                 {'id': 'spec_ops', 'box': [600, 200, 140, 200], 'repeat': 'roster', 'subject': [640, 220, 60, 60]},
                 {'id': 'scarlet', 'box': [760, 200, 140, 200], 'repeat': 'roster', 'subject': [790, 210, 80, 90]}]
        result = self.check_screen(img, cards, not_on_screen=[])
        self.assertIn('repeat', self.failed(result))
        cards[2]['subject'] = [800, 220, 60, 60]
        self.assertNotIn('repeat', self.failed(self.check_screen(img, cards)))

    def test_art_needs_a_detail_look_and_is_zoomed(self):
        self.operator_spec()
        img = Image.new('RGB', (960, 540))
        result = self.check_screen(img, [{'id': 'back', 'box': [40, 40, 60, 50]},
                                         {'id': 'hero', 'box': [200, 100, 300, 400], 'art': True}])
        self.assertIn('detail', self.failed(result))
        self.assertTrue(result['sheet'].endswith('__zoom.png'))
        with Image.open(self.kit / result['sheet']) as sheet:
            self.assertGreater(sheet.height, 600)

    def test_unrequested_change_is_reverted(self):
        self.operator_spec()
        base = self.kit / 'style/concepts/operator__showroom_revision_3.png'
        Image.new('RGB', (960, 540), '#303040').save(base)
        draft = Image.new('RGB', (960, 540), '#303040')
        draw = ImageDraw.Draw(draft)
        draw.rectangle([600, 100, 799, 159], fill='#ffffff')   # Search: asked for
        draw.rectangle([0, 0, 959, 30], fill='#ff0000')        # top bar: nobody asked
        elements = [{'id': 'back', 'box': [40, 40, 60, 50]}, {'id': 'content', 'box': [40, 40, 880, 460]}]
        changed = [{'box': [600, 100, 200, 60], 'request': 'frame transparent cho nút search'}]
        result = self.check_screen(draft, elements, base=str(base), changed=changed)
        self.assertIn('drift', self.failed(result))
        draft_path = self.kit / result['draft']
        spec = self.write('elements.json', {'elements': elements, 'visual': GOOD_VISUAL, 'changed': changed})
        demo_check.revert(self.kit, str(draft_path), str(base), spec)
        again = demo_check.check(self.kit, 'operator', str(draft_path), spec, str(base))
        self.assertEqual(again['status'], 'PASS', again['failures'])
        with Image.open(draft_path) as fixed:
            self.assertEqual(fixed.getpixel((700, 120)), (255, 255, 255))
            self.assertEqual(fixed.getpixel((300, 10)), (48, 48, 64))
        bare = self.write('bare.json', {'elements': elements, 'visual': GOOD_VISUAL,
                                        'changed': [[600, 100, 200, 60]]})
        self.assertIn('scope', self.failed(demo_check.check(self.kit, 'operator', str(draft_path), bare, str(base))))
        approved = self.kit / 'style/concepts/operator__approved.png'
        Image.new('RGB', (960, 540)).save(approved)
        with self.assertRaises(ValueError):
            demo_check.revert(self.kit, str(approved), str(base), spec)

    def test_locked_rules_are_inherited(self):
        self.operator_spec()
        demo_check.locks(self.kit, 'operator', self.write('locks.json', {'rules': [
            {'topic': 'shadow', 'rule': 'thẻ và nút BUY đổ shadow nhẹ', 'quote': 'cho 3 thẻ nhân vật có shadow đổ 1 chút'}]}))
        inherited = demo_check.locks(self.kit, 'operator_owned')['inherits']
        self.assertEqual([r['topic'] for r in inherited], ['shadow'])
        self.assertEqual(demo_check.locks(self.kit, 'operator')['inherits'], [])
        demo_check.functions(self.kit, 'operator_owned', self.write('f2.json', {'sources': ['x'], 'elements': [
            {'id': 'back', 'function': 'quay lại', 'control': 'button'}]}))
        path = self.kit / 'style/concepts/operator_owned__concept_1.png'
        Image.new('RGB', (960, 540)).save(path)
        spec = self.write('e.json', {'elements': [{'id': 'back', 'box': [40, 40, 60, 50]}], 'visual': GOOD_VISUAL})
        result = demo_check.check(self.kit, 'operator_owned', str(path), spec)
        self.assertIn('locks', self.failed(result))
        self.assertIn('shadow', json.dumps(result['failures'], ensure_ascii=False))


class VariantSuggestionTests(unittest.TestCase):
    def test_same_frame_in_another_colour_is_suggested(self):
        # AS73 Lobby: the frame around "+" is the base; the wide red bottom buttons are its 9-sliced variant.
        img = Image.new('RGB', (800, 400), '#101014')
        draw = ImageDraw.Draw(img)

        def frame(x, y, w, h, fill):
            draw.rectangle([x, y, x + w - 1, y + h - 1], fill='#9a9aa0')
            draw.rectangle([x + 4, y + 4, x + w - 5, y + h - 11], fill='#30303a')
            draw.rectangle([x + 4, y + h - 10, x + w - 5, y + h - 5], fill=fill)
        frame(20, 20, 60, 60, '#e0b020')
        frame(150, 300, 220, 60, '#e03040')
        draw.ellipse([500, 20, 560, 80], fill='#3070c0')
        components = {'plus_frame': {'role': 'button', 'placements': [{'screen': 'lobby', 'box': [20, 20, 60, 60]}]},
                      'bottom_btn': {'role': 'button', 'placements': [{'screen': 'lobby', 'box': [150, 300, 220, 60]}]},
                      'gem': {'role': 'button', 'placements': [{'screen': 'lobby', 'box': [500, 20, 60, 60]}]}}
        found = workflow.suggest_variants(img, components, 'lobby')
        self.assertEqual([(f['base'], f['variant']) for f in found], [('plus_frame', 'bottom_btn')])
        components['bottom_btn'].update(variant_of='plus_frame', colors=[['#e0b020', '#e03040']])
        self.assertEqual(workflow.suggest_variants(img, components, 'lobby'), [])


class SkillRuleTests(unittest.TestCase):
    def test_skill_states_the_as73_rules(self):
        skill = (ROOT / 'game-ui-kit/SKILL.md').read_text(encoding='utf-8')
        mockup = (ROOT / 'game-ui-kit/references/mockup.md').read_text(encoding='utf-8')
        proto = (ROOT / 'game-ui-kit/references/prototype.md').read_text(encoding='utf-8')
        for phrase in ('One message, then silence', 'Chốt ảnh tôi tự sửa', 'demo_check.py status',
                       'demo_check.py locks', 'never pasted in', 'Change only what the user named',
                       'suggested_variants', '`reset --hard`', 'demo_check.py functions', 'SAME_SHAPE',
                       'Group by job first', 'UNSURE_SAME_SHAPE', 'VARIANT_STRUCTURE', 'MISSING_CONTROL'):
            self.assertIn(phrase, skill)
        for phrase in ('## Self-check before showing a demo', '## Best base and local edits',
                       '## Function list before drawing', 'Never shrink it with padding',
                       '## What the user sends, and what was locked', 'demo_check.py revert',
                       'Edit only what was asked'):
            self.assertIn(phrase, mockup)
        self.assertIn('Uploaded Image', proto)
        ask = (ROOT / 'game-ui-kit/scripts/ask.py').read_text(encoding='utf-8')
        self.assertNotIn('still waiting for the form', ask)


if __name__ == '__main__':
    unittest.main()
