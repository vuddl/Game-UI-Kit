"""Prototype discovery and actual form behavior for the approved setup revisions."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'game-ui-kit/scripts'))
import ask
import workflow
from uikit import find_browser
import test_form_attachments as browser_tests


class SetupPrefillTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.kit = self.root / 'kit'
        self.project = self.root / 'prototype'
        self.project.mkdir()
        workflow.write(self.kit / 'briefs/prototype_facts.json', {
            'project_path': str(self.project), 'size': [1080, 2400],
            'game_type': 'Puzzle', 'gameplay': 'Ghép các khối cùng màu.',
            'evidence': 'Inspected prototype configuration and gameplay',
        })

    def test_observed_facts_preserve_exact_size_and_genre(self):
        result = ask.prototype_prefill(self.kit, str(self.project))['prefill']
        self.assertEqual(result['orientation']['value']['fields'], {'width': 1080, 'height': 2400})
        self.assertEqual(result['game_type']['value']['label'], 'Puzzle')
        self.assertNotEqual(result['game_type']['value']['choice'], 'other')
        self.assertEqual(result['gameplay']['value'], 'Ghép các khối cùng màu.')

    def test_other_project_does_not_inherit_facts(self):
        result = ask.prototype_prefill(self.kit, str(self.root / 'another'))
        self.assertEqual(result['prefill'], {})
        self.assertIn('Chưa xác định', result['message'])

    def test_unity_settings_supply_size_without_inventing_genre(self):
        other = self.root / 'another'
        settings = other / 'ProjectSettings/ProjectSettings.asset'
        settings.parent.mkdir(parents=True)
        settings.write_text('PlayerSettings:\n  defaultScreenWidth: 1920\n  defaultScreenHeight: 1080\n')
        values = ask.prototype_prefill(self.kit, str(other))['prefill']
        self.assertEqual(values['orientation']['value']['choice'], 'landscape')
        self.assertNotIn('game_type', values)

    def test_font_only_zip_and_direct_font_are_retained_as_kit_resources(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as archive:
            archive.writestr('Base/Font/Display.OTF', b'font-one')
            archive.writestr('Base/Font/Body.ttf', b'font-two')
        files = ask.store_upload(self.kit, 'mockup', 'kit/yes', 'kit.zip', data.getvalue())
        self.assertEqual(len(files), 2)
        self.assertEqual((self.kit / files[0]['path']).read_bytes(), b'font-one')
        self.assertNotIn('archive_skipped', files[0])
        direct = ask.store_upload(self.kit, 'mockup', 'kit/yes', 'Base/Font/Body.ttf', b'font-two')
        self.assertEqual((self.kit / direct[0]['path']).read_bytes(), b'font-two')
        with self.assertRaises(ValueError):
            ask.store_upload(self.kit, 'export', 'screens', 'Body.ttf', b'font-two')

    @unittest.skipUnless(find_browser(), 'Requires Edge or Chrome')
    def test_selecting_prototype_fills_fields_and_preserves_manual_edits(self):
        driver = r'''
<script>
(async () => {
  const result = document.createElement('pre'); document.body.append(result);
  const check = (ok, message) => { if (!ok) throw Error(message); };
  const wait = async fn => { for(let n=0;n<300;n++){ if(fn()) return; await new Promise(r=>setTimeout(r,20)); } throw Error('timeout'); };
  try {
    await wait(() => document.querySelector('#q_input_mode'));
    document.querySelectorAll('#q_input_mode input[type=radio]')[2].click();
    await wait(() => VALUES.game_type?.value?.label === 'Puzzle' && !PREFLIGHTS);
    check(VALUES.orientation.value.fields.height === 2400, 'Custom resolution lost');
    check(document.querySelector('#q_orientation input[type=number]').value === '1080', 'Size not rendered');
    document.querySelector('#q_orientation input[type=radio]').click();
    schedulePrototypePrefill();
    await new Promise(r=>setTimeout(r,100)); await wait(() => !PREFLIGHTS);
    check(VALUES.orientation.value.choice === 'portrait', 'Manual orientation overwritten');
    const path = document.querySelector('#q_project_path input');
    path.focus();
    path.value += '/unknown'; path.dispatchEvent(new Event('input'));
    await new Promise(r=>setTimeout(r,400)); await wait(() => !PREFLIGHTS);
    check(!VALUES.game_type.value, 'Genre leaked from previous project');
    check(VALUES.orientation.value.choice === 'portrait', 'Manual orientation cleared');
    check(document.activeElement?.closest('#q_project_path'), 'Discovery interrupted path editing');
    // Inspect actual serialized values without submitting an incomplete Setup.
    await fetch('/draft', {method:'POST',body:JSON.stringify({answers:VALUES})});
    result.textContent='ATTACHMENT_TEST_PASSED';
  } catch(error) { result.textContent='ATTACHMENT_TEST_FAILED: '+error.stack; }
})();
</script>'''
        out = self.kit / 'briefs/setup.json'
        tester = browser_tests.ClipboardAttachmentTests('runTest')
        tester.submit_in_browser(self.kit, ask.load_form('setup', self.kit),
                                 {'project_path': {'value': str(self.project)}}, out, driver)
        draft = workflow.read(ask.draft_path(self.kit, out))
        self.assertEqual(draft['answers']['orientation']['value']['choice'], 'portrait')

    @unittest.skipUnless(find_browser(), 'Requires Edge or Chrome')
    def test_prototype_with_kit_shows_style_note_and_accepts_folder_fonts(self):
        workflow.write(self.kit / 'briefs/setup.json', {'project_workflow': {'input_mode': 'prototype'}})
        driver = r'''
<script>
(async () => {
  const result = document.createElement('pre'); document.body.append(result);
  const check = (ok, message) => { if (!ok) throw Error(message); };
  const wait = async fn => { for(let n=0;n<300;n++){ if(fn()) return; await new Promise(r=>setTimeout(r,20)); } throw Error('timeout'); };
  try {
    await wait(() => document.querySelector('#q_kit'));
    document.querySelector('#q_kit input[type=radio]').click();
    const note = document.querySelector('#q_style_note textarea');
    check(note && note.getBoundingClientRect().height > 0, 'Style description hidden for supplied kit');
    note.value='Giữ font và đổi sang màu pastel'; note.dispatchEvent(new Event('input'));
    const picker = document.querySelector('#q_kit input[type=file]:not([webkitdirectory])');
    check(picker.accept.includes('.otf') && picker.accept.includes('.ttf'), 'Font picker restricted');
    const files = new DataTransfer();
    for (const name of ['Display.otf','Body.TTF']) {
      const file = new File(['font-data'],name);
      Object.defineProperty(file,'webkitRelativePath',{value:'Base/Font/'+name}); files.items.add(file);
    }
    const folder = document.querySelector('#q_kit input[webkitdirectory]');
    folder.files=files.files; folder.dispatchEvent(new Event('change'));
    await wait(() => !UPLOADS);
    check(VALUES.kit.value.files.length===2,'Folder fonts dropped');
    check(VALUES.style_note.value.includes('pastel'),'Style note lost');
    await fetch('/draft', {method:'POST',body:JSON.stringify({answers:VALUES})});
    result.textContent='ATTACHMENT_TEST_PASSED';
  } catch(error) { result.textContent='ATTACHMENT_TEST_FAILED: '+error.stack; }
})();
</script>'''
        out = self.kit / 'briefs/mockup/test.json'
        browser_tests.ClipboardAttachmentTests('runTest').submit_in_browser(self.kit, ask.load_form('mockup', self.kit), {}, out, driver)
        draft = workflow.read(ask.draft_path(self.kit, out))
        self.assertEqual(len(draft['answers']['kit']['value']['files']), 2)


if __name__ == '__main__':
    unittest.main()
