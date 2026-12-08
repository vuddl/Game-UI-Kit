"""Multi-line text boxes grow with their text, from about 3 lines to 55% of the window, then scroll."""
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'game-ui-kit/scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask
import test_form_attachments as attachments
from test_form_attachments import find_browser

LINES = '\\n'.join(f'- change {i}' for i in range(6))


@unittest.skipUnless(find_browser(), 'Requires Edge or Chrome')
class TextAutogrowTests(unittest.TestCase):
    submit_in_browser = attachments.ClipboardAttachmentTests.submit_in_browser

    def test_prefilled_typed_long_and_dragged_text(self):
        with tempfile.TemporaryDirectory() as folder:
            kit = Path(folder) / 'kit'
            path = kit / 'style/concepts/lobby__concept_1.png'
            path.parent.mkdir(parents=True)
            Image.new('RGB', (96, 54), 'purple').save(path)
            ask.PREVIEW.update(kind='concepts', screens=['lobby__concept_1'])
            self.addCleanup(ask.PREVIEW.update, kind='mockups', screens=[])
            form = ask.load_form('revise', kit)
            prefill = {'versions': {'value': [{'choice': 'lobby__concept_1', 'label': 'Demo đang chỉnh',
                                               'note': LINES.replace('\\n', '\n')}]}}
            driver = r"""
<script>
(async () => {
  const check = (ok, label) => { if (!ok) throw Error(label); };
  const frame = () => new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));
  try {
    while (!document.querySelector('#q_versions textarea')) await frame();
    await frame();
    const t = document.querySelector('#q_versions textarea');
    const line = parseFloat(getComputedStyle(t).lineHeight);
    check(t.clientHeight >= 6 * line - 2 && t.scrollHeight <= t.clientHeight + 1, 'Prefilled text is not fully shown: ' + t.clientHeight);
    const set = value => { t.value = value; t.dispatchEvent(new Event('input', {bubbles: true})); };
    set('one line');
    check(t.clientHeight >= 3 * line - 2 && t.clientHeight < 4 * line, 'Short text is not about 3 lines: ' + t.clientHeight);
    set(Array.from({length: 80}, (_, i) => 'line ' + i).join('\n'));
    const limit = Math.round(innerHeight * 0.55);
    check(Math.abs(t.offsetHeight - limit) <= 1 && getComputedStyle(t).overflowY === 'auto', 'Long text is not capped with a scroll bar');
    set('short again');
    t.style.height = '300px';
    t.dispatchEvent(new PointerEvent('pointerup', {bubbles: true}));
    set('short again!');
    check(t.offsetHeight === 300, 'A dragged height was not kept: ' + t.offsetHeight);
    set('final note');
    await submit();
    check(submitted, 'Submit failed');
    app.append(el('pre', {text: 'ATTACHMENT_TEST_PASSED'}));
  } catch (error) { app.append(el('pre', {text: String(error)})); }
})();
</script>
"""
            record = self.submit_in_browser(kit, form, prefill, kit / 'briefs/mockup/concept_revisions/x.json', driver)
            self.assertEqual(record['versions'][0]['change'], 'final note')


if __name__ == '__main__':
    unittest.main()
