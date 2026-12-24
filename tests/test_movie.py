import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import movie


class MovieTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'film'
        movie.initialize(self.root)

    def change(self, transform):
        file = self.root / 'movie.json'
        data = json.loads(file.read_text())
        transform(data)
        file.write_text(json.dumps(data))

    def test_duplicate_id_rejected(self):
        self.change(lambda d: d['shots'][1].update(id='SH001'))
        with self.assertRaises(ValueError):
            movie.load(self.root)

    def test_path_escape_rejected(self):
        (self.root.parent / 'outside.png').touch()
        self.change(lambda d: d['shots'][0].update(asset='../outside.png'))
        with self.assertRaises(ValueError):
            movie.load(self.root)

    def test_nonfinite_duration_rejected(self):
        self.change(lambda d: d['shots'][0].update(duration=float('nan')))
        with self.assertRaises(ValueError):
            movie.load(self.root)

    def test_init_preserves_project(self):
        before = (self.root / 'movie.json').read_bytes()
        with self.assertRaises(ValueError):
            movie.initialize(self.root)
        self.assertEqual(before, (self.root / 'movie.json').read_bytes())

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg/ffprobe required')
    def test_render_and_real_asset_assembly(self):
        self.change(lambda d: d.update(width=320, height=180, shots=[dict(d['shots'][0], duration=0.5)]))
        root, data = movie.load(self.root)
        with self.assertRaisesRegex(ValueError, 'Missing assets'):
            movie.render(root, data, root / 'missing.mp4')
        card = root / 'assets/shots/card.mp4'
        movie.render(root, data, card, placeholders=True)
        self.change(lambda d: d['shots'][0].update(asset='assets/shots/card.mp4', duration=1))
        root, data = movie.load(self.root)
        out = root / 'exports/result.mp4'
        movie.render(root, data, out)
        result = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(out)]))
        self.assertEqual([s['codec_type'] for s in result['streams']], ['video'])
        self.assertEqual(result['streams'][0]['width'], 320)
        self.assertAlmostEqual(float(result['format']['duration']), 1, delta=0.1)
        with self.assertRaisesRegex(ValueError, 'Output exists'):
            movie.render(root, data, out)


if __name__ == '__main__':
    unittest.main()
