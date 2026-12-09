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
        spec = self.write('elements.json', {'elements': elements, 'visual': GOOD_VISUAL, 'provided': [], **extra})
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
        spec = self.write('elements.json', {'elements': self.GOOD, 'provided': [],
                                            'visual': {'corners': {'pass': False, 'note': 'bo góc'}}})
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
        result = self.run_check(self.GOOD, local, base=str(base), asked=['đổi màu vàng'], changed=[
            {'box': [700, 40, 100, 30], 'request': 'đổi màu vàng', 'result': 'ô vàng đổi từ đỏ sang trắng'}])
        self.assertTrue((self.kit / result['changes']).is_file())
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
        spec = self.write('elements.json', {'elements': layout, 'visual': GOOD_VISUAL, 'provided': [], **extra})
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
        asked = ['frame transparent cho nút search']
        changed = [{'box': [600, 100, 200, 60], 'request': asked[0], 'result': 'khung search thành trắng'}]
        result = self.check_screen(draft, elements, base=str(base), changed=changed, asked=asked)
        self.assertIn('drift', self.failed(result))
        draft_path = self.kit / result['draft']
        spec = self.write('elements.json', {'elements': elements, 'visual': GOOD_VISUAL, 'changed': changed,
                                            'asked': asked, 'provided': []})
        demo_check.revert(self.kit, str(draft_path), str(base), spec)
        again = demo_check.check(self.kit, 'operator', str(draft_path), spec, str(base))
        self.assertEqual(again['status'], 'PASS', again['failures'])
        with Image.open(draft_path) as fixed:
            self.assertEqual(fixed.getpixel((700, 120)), (255, 255, 255))
            self.assertEqual(fixed.getpixel((300, 10)), (48, 48, 64))
        bare = self.write('bare.json', {'elements': elements, 'visual': GOOD_VISUAL, 'provided': [],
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
        spec = self.write('e.json', {'elements': [{'id': 'back', 'box': [40, 40, 60, 50]}], 'visual': GOOD_VISUAL,
                                     'provided': []})
        result = demo_check.check(self.kit, 'operator_owned', str(path), spec)
        self.assertIn('locks', self.failed(result))
        self.assertIn('shadow', json.dumps(result['failures'], ensure_ascii=False))


class AfternoonDefectTests(KitCase):
    """AS73 Armory/Profile, afternoon of 2026-12-09: defects the first self-check let through."""

    def test_a_pasted_band_across_the_background_is_a_seam(self):
        # Armory: the old top bar was kept as a band over a new background, and its lower edge showed.
        image = self.image('map__concept_1.png', boxes=[e['box'] for e in self.GOOD])
        img = Image.open(image).convert('RGB')
        band = img.crop((0, 0, 960, 120)).point(lambda v: min(255, v + 40))
        img.paste(band, (0, 0))
        for e in self.GOOD:  # the elements stay as they were, on top
            x, y, w, h = e['box']
            ImageDraw.Draw(img).rectangle([x, y, x + w - 1, y + h - 1], fill='#c03040')
        img.save(image)
        result = self.run_check(self.GOOD, image)
        self.assertIn('seam', self.failed(result))
        self.assertIn('y=120', json.dumps(result['failures'], ensure_ascii=False))
        # A real panel is declared as an element; a line of the background art is named with a reason.
        header = self.GOOD + [{'id': 'header', 'box': [0, 0, 960, 120], 'bleed': True}]
        self.assertEqual(self.run_check(header, image)['status'], 'PASS')
        named = self.run_check(self.GOOD, image, background_edges=[{'axis': 'y', 'at': 120, 'why': 'mép trần trong ảnh nền'}])
        self.assertEqual(named['status'], 'PASS', named['failures'])
        unnamed = self.run_check(self.GOOD, image, background_edges=[{'axis': 'y', 'at': 120, 'why': ''}])
        self.assertIn('seam', self.failed(unnamed))

    def gradient(self, lift=0):
        img = Image.new('RGB', (960, 540))
        img.putdata([(min(255, 30 + x // 8 + lift), min(255, 30 + y // 6 + lift), 60) for y in range(540) for x in range(960)])
        return img

    def test_a_file_the_user_gave_is_used_as_it_is(self):
        # Profile: the showroom background the user supplied was redrawn by the image model.
        source = self.kit / 'inputs/showroom.png'
        source.parent.mkdir(parents=True)
        self.gradient().save(source)
        provided = [{'file': 'inputs/showroom.png', 'box': [0, 0, 960, 540], 'use': 'whole', 'quote': 'lấy chính xác bg'}]

        def draft(background, name):
            for e in self.GOOD:
                x, y, w, h = e['box']
                ImageDraw.Draw(background).rectangle([x, y, x + w - 1, y + h - 1], fill='#c03040')
            path = self.kit / 'style/concepts' / name
            background.save(path)
            return path
        exact = self.run_check(self.GOOD, draft(self.gradient(), 'map__concept_1.png'), provided=provided)
        self.assertEqual(exact['status'], 'PASS', exact['failures'])
        redrawn = self.run_check(self.GOOD, draft(self.gradient(lift=40), 'map__concept_2.png'), provided=provided)
        self.assertEqual(self.failed(redrawn), {'provided'})
        # The list is always given, even when empty.
        spec = self.write('none.json', {'elements': self.GOOD, 'visual': GOOD_VISUAL})
        image = self.image('map__concept_3.png', boxes=[e['box'] for e in self.GOOD])
        self.assertIn('provided', self.failed(demo_check.check(self.kit, 'map', str(image), spec)))

    def test_only_the_named_part_of_a_screenshot_is_taken(self):
        # Armory Locked: the ads icon came pasted with the yellow background of the screenshot.
        shot = Image.new('RGB', (200, 120), '#f0c020')
        ImageDraw.Draw(shot).polygon([(80, 30), (80, 90), (130, 60)], fill='#ffffff')
        (self.kit / 'inputs').mkdir()
        shot.save(self.kit / 'inputs/ads.png')
        provided = [{'file': 'inputs/ads.png', 'box': [420, 200, 80, 80], 'use': 'part', 'part': [60, 20, 80, 80]}]
        base = Image.open(self.image('map__concept_1.png', boxes=[e['box'] for e in self.GOOD])).convert('RGB')
        pasted = base.copy()
        pasted.paste(shot.crop((60, 20, 140, 100)), (420, 200))
        path = self.kit / 'style/concepts/map__concept_2.png'
        pasted.save(path)
        self.assertEqual(self.failed(self.run_check(self.GOOD, path, provided=provided)), {'provided'})
        clean = base.copy()
        ImageDraw.Draw(clean).polygon([(440, 210), (440, 270), (490, 240)], fill='#ffffff')
        clean.save(path)
        result = self.run_check(self.GOOD, path, provided=provided)
        self.assertEqual(result['status'], 'PASS', result['failures'])

    def test_a_revision_is_done_only_with_evidence(self):
        # Armory: "có thực sự sửa chưa?" — the card border was reported fixed and looked as at the start.
        boxes = [e['box'] for e in self.GOOD]
        first = self.image('map__concept_1.png', boxes=boxes)
        self.assertEqual(self.run_check(self.GOOD, first)['status'], 'PASS')
        ask = 'viền thẻ xước nhẹ'
        region = {'box': [400, 200, 200, 100], 'request': ask, 'result': 'viền thẻ thêm vân trắng'}
        second = Image.open(first).convert('RGB')
        ImageDraw.Draw(second).rectangle([400, 200, 599, 299], fill='#909090')
        rev1 = self.kit / 'style/concepts/map__revision_1.png'
        second.save(rev1)
        ok = self.run_check(self.GOOD, rev1, base=str(first), asked=[ask], changed=[region])
        self.assertEqual(ok['status'], 'PASS', ok['failures'])
        # No list of asks, an ask without a region, a region that did not change, a region without a result.
        self.assertIn('evidence', self.failed(self.run_check(self.GOOD, rev1, base=str(first), changed=[region])))
        two = self.run_check(self.GOOD, rev1, base=str(first), asked=[ask, 'hạ súng xuống'], changed=[region])
        self.assertIn('hạ súng xuống', json.dumps(two['failures'], ensure_ascii=False))
        same = self.run_check(self.GOOD, rev1, base=str(first), asked=[ask], changed=[dict(region, box=[400, 320, 200, 100])])
        self.assertIn('evidence', self.failed(same))
        bare = self.run_check(self.GOOD, rev1, base=str(first), asked=[ask], changed=[{'box': region['box'], 'request': ask}])
        self.assertIn('evidence', self.failed(bare))
        self.assertEqual(self.run_check(self.GOOD, rev1, base=str(first), asked=[ask], changed=[region])['status'], 'PASS')
        # The next revision puts the region back as it was at the start: refused, unless the user asked for that.
        rev2 = self.kit / 'style/concepts/map__revision_2.png'
        Image.open(first).save(rev2)
        back = {'box': region['box'], 'request': 'viền bớt vụn', 'result': 'bỏ vân'}
        slid = self.run_check(self.GOOD, rev2, base=str(rev1), asked=['viền bớt vụn'], changed=[back])
        self.assertIn('map__concept_1', json.dumps(slid['failures'], ensure_ascii=False))
        wanted = self.run_check(self.GOOD, rev2, base=str(rev1), asked=['viền bớt vụn'],
                                changed=[dict(back, restores='map__concept_1')])
        self.assertEqual(wanted['status'], 'PASS', wanted['failures'])

    def frame(self, draw, x, y, w, h, extra=None):
        draw.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=14, fill='#b02030', outline='#601018', width=4)
        if extra:
            draw.rounded_rectangle([x, y, x + w - 1, y + h - 1], radius=14, outline=extra, width=3)

    def test_a_part_made_like_a_sample_copies_it(self):
        # Armory Locked: the button got a white border its sample never had.
        approved = Image.new('RGB', (960, 540), '#202028')
        self.frame(ImageDraw.Draw(approved), 100, 100, 240, 90)
        approved.save(self.kit / 'style/concepts/lobby__approved.png')
        self.write('briefs/mockup/components.json', {
            'components': {'btn_primary': {'role': 'button', 'placements': [{'screen': 'lobby', 'box': [100, 100, 240, 90]}]}},
            'measured_on': {'lobby': {'image': 'style/concepts/lobby__approved.png', 'sha256': 'x'}}})
        elements = self.GOOD + [{'id': 'buy', 'box': [400, 200, 300, 90], 'like': 'btn_primary'}]
        for extra, want in ((None, 'PASS'), ('#ffffff', 'FAIL')):
            img = Image.open(self.image('map__concept_1.png', boxes=[e['box'] for e in self.GOOD])).convert('RGB')
            self.frame(ImageDraw.Draw(img), 400, 200, 300, 90, extra)
            path = self.kit / 'style/concepts/map__concept_2.png'
            img.save(path)
            result = self.run_check(elements, path)
            self.assertEqual(result['status'], want, result['failures'])
        self.assertEqual(self.failed(result), {'like'})
        sample = [dict(elements[-1], like={'file': 'style/concepts/lobby__approved.png', 'box': [100, 100, 240, 90]})]
        self.assertEqual(self.failed(self.run_check(self.GOOD + sample, path)), {'like'})

    def test_lettering_must_read_against_what_is_behind_it(self):
        # Armory Locked: the bright red price could not be read on the red-orange button.
        for ink, want in (('#ff3050', {'contrast'}), ('#600818', set())):
            img = Image.open(self.image('map__concept_1.png', boxes=[e['box'] for e in self.GOOD])).convert('RGB')
            draw = ImageDraw.Draw(img)
            draw.rectangle([400, 200, 699, 289], fill='#e05038')
            for x in range(440, 660, 24):
                draw.rectangle([x, 220, x + 9, 269], fill=ink)
            path = self.kit / 'style/concepts/map__concept_2.png'
            img.save(path)
            price = {'id': 'price', 'box': [400, 200, 300, 90], 'value': '200,000', 'text': [430, 212, 240, 66]}
            self.assertEqual(self.failed(self.run_check(self.GOOD + [price], path)), want)

    def test_layers_for_hand_editing_share_the_demo_canvas(self):
        # Profile: "tách cho tôi thành ui riêng 1 bản, nền và nhân vật riêng 1 bản, cùng nằm trên 1920x1080".
        scene = self.gradient()
        ui = Image.new('RGBA', (960, 540), (0, 0, 0, 0))
        ImageDraw.Draw(ui).rectangle([600, 100, 899, 399], fill=(200, 40, 50, 255))
        draft = scene.copy()
        draft.paste(ui, (0, 0), ui)
        ImageDraw.Draw(draft).rectangle([0, 500, 959, 539], fill='#101010')  # a dim strip the layers leave out
        paths = {}
        for name, img in (('draft', draft), ('ui', ui), ('scene', scene)):
            paths[name] = self.kit / 'style/concepts' / f'map__revision_1{"" if name == "draft" else "_" + name}.png'
            img.save(paths[name])
        result = demo_check.layers(self.kit, 'map', str(paths['draft']), str(paths['ui']), str(paths['scene']))
        self.assertEqual(result['status'], 'SAVED', result)
        self.assertEqual(result['ui'], 'style/edit_layers/map/map__revision_1__ui.png')
        self.assertEqual((self.kit / result['scene']).read_bytes(), paths['scene'].read_bytes())
        self.assertGreater(result['differs_from_draft']['share'], 0.05)
        # Export scans every PNG of the kit: a layer's name never ends in a state word, whatever the draft is called.
        pressed = self.kit / 'style/concepts/map__play_pressed.png'
        draft.save(pressed)
        named = demo_check.layers(self.kit, 'map', str(pressed), str(paths['ui']), str(paths['scene']))
        for key in ('ui', 'scene'):
            self.assertRegex(Path(named[key]).stem, r'__(ui|scene)$')
            self.assertNotRegex(Path(named[key]).stem, r'_(pressed|disabled)(_\d+)?$')
        # Waiting for the edited image is a step, not a question: the hand-over and the question file stay in step.
        mockup = (ROOT / 'game-ui-kit/references/mockup.md').read_text(encoding='utf-8')
        self.assertIn('It is a step, not a recorded question', mockup)
        workflow.checkpoint(self.kit)
        handoff = json.loads((self.kit / '.gui/handoff.json').read_text(encoding='utf-8'))
        self.assertFalse(handoff['pending_question'])
        self.assertFalse((self.kit / '.gui/question.json').exists())
        ui.crop((600, 100, 900, 400)).save(paths['ui'])  # cut to its bounds: position lost
        self.assertEqual(demo_check.layers(self.kit, 'map', *(str(paths[k]) for k in ('draft', 'ui', 'scene')))['status'], 'FAIL')
        moved = Image.new('RGBA', (960, 540), (0, 0, 0, 0))
        ImageDraw.Draw(moved).rectangle([100, 100, 399, 399], fill=(200, 40, 50, 255))
        moved.save(paths['ui'])
        self.assertEqual(demo_check.layers(self.kit, 'map', *(str(paths[k]) for k in ('draft', 'ui', 'scene')))['status'], 'FAIL')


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
        # Afternoon of 2026-12-09: seams, the user's own files, evidence, samples, contrast, layers, new chat.
        for phrase in ('Tách lớp để tự sửa', 'demo_check.py layers', 'Làm tiếp ở chat mới', 'never report an ask as done',
                       'listed in `provided`, never redrawn', 'marked `like`'):
            self.assertIn(phrase, skill)
        for phrase in ('## Layers for hand editing', '**Seams on the background.**', '**Files the user gave.**',
                       '**Evidence.**', '**Like a sample.**', '**Contrast.**', 'Report only what the check proved'):
            self.assertIn(phrase, mockup)
        ask = (ROOT / 'game-ui-kit/scripts/ask.py').read_text(encoding='utf-8')
        self.assertNotIn('still waiting for the form', ask)


if __name__ == '__main__':
    unittest.main()
