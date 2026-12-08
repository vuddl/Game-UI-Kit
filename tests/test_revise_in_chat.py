"""One demo is revised in chat; options keep what was typed when unselected; images never toggle options."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'game-ui-kit/scripts'
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask
import test_form_attachments as attachments
from test_form_attachments import find_browser


def concept_kit(folder, *stems):
    kit = Path(folder) / 'kit'
    for stem in stems:
        path = kit / f'style/concepts/{stem}.png'
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (96, 54), 'purple').save(path)
    return kit


def run_ask(kit, *extra):
    return subprocess.run([sys.executable, '-X', 'utf8', str(SCRIPTS / 'ask.py'), 'revise', str(kit), '--kind', 'concepts',
                           *extra], capture_output=True, text=True, encoding='utf-8', timeout=60)


class ReviseInChatTests(unittest.TestCase):
    def test_one_demo_saves_the_chat_reply_like_the_form(self):
        with tempfile.TemporaryDirectory() as folder:
            kit = concept_kit(folder, 'lobby__concept_1')
            picture = Path(folder) / 'pasted.png'
            Image.new('RGB', (10, 10), 'green').save(picture)
            out = 'briefs/mockup/concept_revisions/lobby__concept_1.json'
            run = run_ask(kit, '--screens', 'lobby__concept_1', '--out', out,
                          '--chat', 'Đổi nút Start sang màu xanh', '--attach', str(picture))
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn('"SUBMITTED"', run.stdout)
            record = json.loads((kit / out).read_text(encoding='utf-8'))
            self.assertEqual(record['kind'], 'concepts')
            self.assertEqual(record['source'], 'chat')
            self.assertEqual(record['quote'], 'Đổi nút Start sang màu xanh')
            [version] = record['versions']
            self.assertEqual((version['layout'], version['label'], version['change']),
                             ('lobby__concept_1', 'Demo đang chỉnh', 'Đổi nút Start sang màu xanh'))
            [attached] = version['files']
            self.assertEqual(attached['name'], 'pasted.png')
            self.assertTrue((kit / attached['path']).is_file())
            self.assertTrue(attached['path'].startswith('inputs/revise/versions/'))
            # The same answer shape the form posts.
            self.assertEqual(record['answers']['versions']['value'][0]['note'], 'Đổi nút Start sang màu xanh')
            self.assertEqual(ask.clean_inputs(kit), 0)

    def test_chat_is_refused_for_several_drafts_or_an_empty_reply(self):
        with tempfile.TemporaryDirectory() as folder:
            kit = concept_kit(folder, 'lobby__concept_1', 'shop__concept_1')
            out = 'briefs/mockup/concept_revisions/x.json'
            several = run_ask(kit, '--screens', 'lobby__concept_1,shop__concept_1', '--out', out, '--chat', 'x')
            self.assertNotEqual(several.returncode, 0)
            self.assertIn('open the form', several.stderr)
            empty = run_ask(kit, '--screens', 'lobby__concept_1', '--out', out, '--chat', '  ')
            self.assertNotEqual(empty.returncode, 0)
            self.assertFalse((kit / out).exists())

    def test_skill_documents_chat_for_one_draft(self):
        skill = (ROOT / 'game-ui-kit/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('On **Sửa demo** for this one draft, do not open a form', skill)
        self.assertIn('--chat "<the user\'s words>"', skill)
        self.assertIn('When several drafts need changes at once, open `revise`', skill)
        self.assertIn('waiting for demo change in chat <draft_stem>', skill)
        self.assertIn('pass their message verbatim, never a summary', skill)
        self.assertIn('cannot be saved to a file, say so and open the `revise` form', skill)


@unittest.skipUnless(find_browser(), 'Requires Edge or Chrome')
class ReviseFormKeepsTextTests(unittest.TestCase):
    submit_in_browser = attachments.ClipboardAttachmentTests.submit_in_browser

    def test_image_click_and_unselect_keep_the_note(self):
        with tempfile.TemporaryDirectory() as folder:
            kit = concept_kit(folder, 'lobby__concept_1', 'shop__concept_1')
            ask.PREVIEW.update(kind='concepts', screens=['lobby__concept_1', 'shop__concept_1'])
            self.addCleanup(ask.PREVIEW.update, kind='mockups', screens=[])
            form = ask.load_form('revise', kit)
            driver = r"""
<script>
(async () => {
  const check = (ok, label) => { if (!ok) throw Error(label); };
  try {
    while (!document.querySelector('#q_versions')) await new Promise(r => setTimeout(r, 20));
    const q = () => document.querySelector('#q_versions');
    const boxes = () => q().querySelectorAll('input[type=checkbox]');
    boxes()[0].click();
    boxes()[1].click();
    const note = () => q().querySelector('.opt textarea');
    check(note(), 'No note after selecting: ' + q().innerHTML.slice(0, 600));
    note().value = 'Make Start green';
    note().dispatchEvent(new Event('input'));
    const image = q().querySelector('.opt .image-thumb');
    check(image && !image.closest('label'), 'The image is inside the option label');
    image.click();
    check(boxes()[0].checked, 'Clicking the image unselected the demo');
    document.querySelector('dialog.image-viewer .viewer-close')?.click();
    boxes()[0].click();
    check(!boxes()[0].checked && VALUES.versions.value.length === 1, 'Unselect did not remove the demo from the answer');
    boxes()[0].click();
    check(note().value === 'Make Start green', 'Reselecting lost the note');
    const second = q().querySelectorAll('.opt textarea')[1];
    second.value = 'Bigger title';
    second.dispatchEvent(new Event('input'));
    boxes()[1].click();
    await submit();
    check(submitted, 'Submit failed');
    app.append(el('pre', {text: 'ATTACHMENT_TEST_PASSED'}));
  } catch (error) { app.append(el('pre', {text: String(error)})); }
})();
</script>
"""
            record = self.submit_in_browser(kit, form, {}, kit / 'briefs/mockup/concept_revisions/x.json', driver)
            self.assertEqual([(v['layout'], v['change']) for v in record['versions']],
                             [('lobby__concept_1', 'Make Start green')])


if __name__ == '__main__':
    unittest.main()
