#!/usr/bin/env python3
"""Local movie production tools. Python 3.10+, FFmpeg for rendering."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def load(project):
    root = Path(project).resolve()
    data = json.loads((root / 'movie.json').read_text())
    if not isinstance(data.get('title'), str) or not data['title'].strip():
        raise ValueError('title must be a nonempty string')
    for key, low, high in [('width', 64, 3840), ('height', 64, 2160), ('fps', 1, 60)]:
        v = data.get(key)
        if type(v) is not int or not low <= v <= high:
            raise ValueError(f'{key} must be an integer between {low} and {high}')
    if data['width'] % 2 or data['height'] % 2:
        raise ValueError('width and height must be even')
    if not isinstance(data.get('shots'), list) or not data['shots']:
        raise ValueError('at least one shot is required')
    seen = set()
    for shot in data['shots']:
        sid = shot.get('id', '')
        if not re.fullmatch(r'[A-Za-z0-9_-]+', sid) or sid in seen:
            raise ValueError('shot IDs must be unique letters, numbers, underscores or hyphens')
        seen.add(sid)
        d = shot.get('duration')
        if type(d) not in (float, int) or not math.isfinite(d) or not 0 < d <= 120:
            raise ValueError(f'{sid}: duration must be between 0 and 120 seconds')
        for key in ('description', 'prompt'):
            if not isinstance(shot.get(key), str) or not shot[key].strip():
                raise ValueError(f'{sid}: {key} is required')
        asset = shot.get('asset')
        if asset:
            path = (root / asset).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f'{sid}: asset must be an existing file inside the project')
            if path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.mp4', '.mov', '.mkv'}:
                raise ValueError(f'{sid}: unsupported asset format')
    return root, data


def initialize(path):
    root = Path(path)
    root.mkdir(parents=True, exist_ok=True)
    if (root / 'movie.json').exists():
        raise ValueError('movie.json already exists; refusing to overwrite')
    for folder in ('assets/references', 'assets/shots', 'assets/audio', 'exports', 'production'):
        (root / folder).mkdir(parents=True, exist_ok=True)
    data = {'title': 'Untitled animated short', 'width': 1280, 'height': 720, 'fps': 24,
            'style': 'Original stylized 3D animation, cinematic lighting, consistent character design',
            'shots': [{'id': f'SH{i:03}', 'duration': 3, 'description': description,
                       'prompt': f'{description}. Preserve approved character reference, costume and palette. No text or watermark.',
                       'asset': None} for i, description in enumerate([
                           'Wide establishing shot of a quiet observatory above the clouds',
                           'Medium shot of a small robot discovering a glowing seed',
                           'Close shot as the seed opens and reflects in the robot eyes'], 1)]}
    (root / 'movie.json').write_text(json.dumps(data, indent=2) + '\n')
    (root / 'production/brief.md').write_text('# Film brief\n\nAudience: TBD\nLogline: TBD\nRuntime: TBD\nBudget: 0 by default\nStyle: TBD\nDelivery: 16:9, 720p, 24fps preview\n')
    (root / 'production/characters.md').write_text('# Character bible\n\nFor each character record silhouette, proportions, colors, costume, expressions, approved reference paths and forbidden variations.\n')
    (root / 'production/asset-register.csv').write_text('path,source,license_or_permission,character,shot,model,seed,notes\n')
    print(f'Created {root}')


def prompts(root, data):
    out = root / 'production/prompts.md'
    text = f'# {data["title"]} — generation handoff\n\nStyle: {data.get("style", "See style bible")}\n'
    for shot in data['shots']:
        text += f'\n## {shot["id"]} ({shot["duration"]}s)\n\n{shot["prompt"]}\n\nAsset: {shot.get("asset") or "MISSING"}\n'
    out.parent.mkdir(exist_ok=True)
    out.write_text(text)
    print(out)


def render(root, data, output, placeholders=False):
    if not shutil.which('ffmpeg'):
        raise ValueError('Install FFmpeg and place it on PATH')
    missing = [s['id'] for s in data['shots'] if not s.get('asset')]
    if missing and not placeholders:
        raise ValueError('Missing assets: ' + ', '.join(missing) + '; use animatic for placeholder review')
    output = Path(output).resolve()
    if output.exists():
        raise ValueError('Output exists; choose a new filename')
    output.parent.mkdir(parents=True, exist_ok=True)
    width, height, fps = (data[k] for k in ('width', 'height', 'fps'))
    def run(args):
        result = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-nostdin', *args], capture_output=True, text=True)
        if result.returncode:
            raise ValueError(result.stderr.strip())
    with tempfile.TemporaryDirectory(prefix='movie-') as tmp:
        temp = Path(tmp)
        for i, shot in enumerate(data['shots']):
            args = []
            asset = shot.get('asset')
            if asset:
                path = (root / asset).resolve()
                if path.suffix.lower() in {'.png', '.jpg', '.jpeg', '.webp'}:
                    args += ['-loop', '1', '-i', str(path)]
                else:
                    args += ['-i', str(path)]
                vf = f'scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},tpad=stop_mode=clone:stop_duration={shot["duration"]}'
            else:
                args += ['-f', 'lavfi', '-i', f'color=c=0x182438:s={width}x{height}:r={fps}']
                # IDs are validated; labels identify placeholders without implying generated imagery.
                vf = f'drawtext=text={shot["id"]}:fontcolor=white:fontsize=48:x=(w-tw)/2:y=(h-th)/2'
            run([*args, '-vf', vf, '-t', str(shot['duration']), '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(temp / f'{i:05}.mp4')])
        (temp / 'concat.txt').write_text(''.join(f"file '{i:05}.mp4'\n" for i in range(len(data['shots']))))
        run(['-f', 'concat', '-safe', '1', '-i', str(temp / 'concat.txt'), '-c', 'copy', '-movflags', '+faststart', '-n', str(output)])
    print(f'{output} (silent; {"placeholder review" if placeholders else "assembled picture"})')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    for name in ('init', 'validate', 'prompts', 'status', 'animatic', 'assemble'):
        cmd = subs.add_parser(name)
        cmd.add_argument('project')
        if name in ('animatic', 'assemble'):
            cmd.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        if args.command == 'init':
            initialize(args.project)
            return
        root, data = load(args.project)
        if args.command == 'validate':
            print(f'Valid manifest: {len(data["shots"])} shots')
        elif args.command == 'status':
            print(json.dumps({'title': data['title'], 'seconds': sum(s['duration'] for s in data['shots']),
                              'shots': len(data['shots']), 'missing_assets': [s['id'] for s in data['shots'] if not s.get('asset')]}, indent=2))
        elif args.command == 'prompts':
            prompts(root, data)
        else:
            render(root, data, args.output, args.command == 'animatic')
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
