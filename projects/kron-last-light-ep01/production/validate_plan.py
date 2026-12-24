#!/usr/bin/env python3
"""Check the KRON ep01 plan. shotlist.json is the source; movie.json is derived.

python projects/kron-last-light-ep01/production/validate_plan.py          check only
python projects/kron-last-light-ep01/production/validate_plan.py --sync   rebuild movie.json and prompts/, then check
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
TOP = {'title', 'episode', 'width', 'height', 'fps', 'narrative_duration_sec', 'opening_title_duration_sec',
       'end_credits_duration_sec', 'transition_overlap_total_sec', 'estimated_final_duration_sec',
       'approval_status', 'shots', 'post_captions', 'pending_decisions'}
SHOT = {'shot_id', 'duration_sec', 'shot_type', 'camera_movement', 'subject_action', 'lighting',
        'voiceover_text', 'dialogue', 'video_prompt', 'characters', 'location', 'elemental_color', 'action_beats',
        'sound_design_notes', 'continuity_checks', 'reference_requirements', 'expected_clip_path'}
LOCK = {'KRON': 'KRON', "K'darr": 'KDARR', 'Jioraa': 'JIORAA', "K'rolak": 'KROLAK', 'Vaelen': 'VAELEN',
        'Rygor': 'RYGOR', 'Jake Moreno': 'JAKE', 'Adrian Vale': 'ADRIAN', 'Han Ji-ho': 'JIHO',
        'Rudrani Varma': 'RUDRANI', 'Marcus Cole': 'MARCUS', 'Child apparition': 'CHILD'}
# Per shot: environment locks, exact cast, words that prove the required beat is present.
PLAN = [
    (['ENV_FLAGSHIP'], ['Vaelen', 'Rygor', "K'rolak"], ['filing']),
    (['ENV_SANCTUM'], ['Jioraa'], ['tear freezes']),
    (['ENV_RIDGE', 'HEIGHT'], ['KRON', "K'darr"], ['knocks the staff aside', 'keeps hold of the staff']),
    (['ENV_RIDGE', 'HEIGHT'], ['KRON', "K'darr", 'Child apparition'], ['opens the fist', 'crying child', 'planted']),
    (['ENV_RIDGE', 'HEIGHT', 'KDARR_TRUE'], ['KRON', "K'darr", 'Child apparition'], ['milky white', 'dissolves completely', 'forked head out of the ash']),
    (['ENV_RIDGE'], ['KRON'], ['Five separate lights', 'Earth']),
    (['ENV_NYC', 'PULSE'], ['Jake Moreno'], ['pour into the hilt']),
    (['ENV_VALE', 'PULSE'], ['Adrian Vale'], ['column of rain', 'trident']),
    (['ENV_SEOUL', 'DIMMING', 'PULSE', 'PARTNER'], ['Han Ji-ho'], ['releases the rope', 'catching the partner', 'blade spins', 'wind']),
    (['ENV_HYDERABAD', 'DIMMING', 'PULSE'], ['Rudrani Varma'], ['two hammers', 'crack splits']),
    (['ENV_LONDON', 'PULSE'], ['Marcus Cole', 'KRON'], ['broom crumbles to ash', 'javelin', 'vision of KRON']),
    (['ENV_ORBIT'], [], ['widens', 'tear', 'Earth']),
]
COLORS = {7: 'crimson red', 8: 'cobalt blue', 9: 'emerald green', 10: 'radiant gold', 11: 'pure white'}


def derive(plan, old=None):
    assets = {s['id']: s.get('asset') for s in (old or {}).get('shots', [])}
    return {**{k: plan[k] for k in ('title', 'style', 'width', 'height', 'fps')},
            'shots': [{'id': s['shot_id'], 'duration': s['duration_sec'], 'description': s['subject_action'],
                       'prompt': s['video_prompt'], 'asset': assets.get(s['shot_id'])} for s in plan['shots']]}


def prompt_files(plan):
    """Paste-ready text files. shot_NN.txt holds only the prompt."""
    files = {f'{s["shot_id"]}.txt': s['video_prompt'] + '\n' for s in plan['shots']}
    for shot in plan['shots']:
        split = shot.get('optional_split')
        if not split:
            continue
        text = (f'{shot["shot_id"].upper()} - OPTIONAL TWO-SEGMENT PLAN\n\n{split["use"]}\n'
                f'Split: {split["split_at_sec"]}s. Total: {split["total_duration_sec"]}s. Join: {split["join"]}\n'
                'If the service only offers longer clips, generate longer and trim to these lengths.\n'
                'If it accepts a starting image, use the approved last frame of segment A to start segment B.\n'
                'Start segment B at the framing size, camera height and lens where segment A ended.\n'
                'Paste only the text under PROMPT.\n')
        for seg in split['segments']:
            text += (f'\n{"=" * 72}\n{seg["segment_id"]}: {seg["parent_start_sec"]}s to {seg["parent_end_sec"]}s of the shot, '
                     f'{seg["duration_sec"]}s\nSave as: {seg["expected_clip_path"]}\n\nPROMPT\n{seg["video_prompt"]}\n')
        files[f'{shot["shot_id"]}_split_optional.txt'] = text
    return files


def check(plan, movie, locks, folder=None):
    errors = []

    def need(ok, message):
        if not ok:
            errors.append(message)

    need(TOP <= plan.keys(), f'missing top-level fields: {sorted(TOP - plan.keys())}')
    shots = plan.get('shots', [])
    for shot in shots:
        need(SHOT <= shot.keys(), f'{shot.get("shot_id")}: missing {sorted(SHOT - shot.keys())}')
    need([s.get('shot_id') for s in shots] == [f'shot_{i:02}' for i in range(1, 13)],
         'IDs must be shot_01 through shot_12 in order')
    if errors:
        return errors
    need((plan['width'], plan['height'], plan['fps']) == (1920, 1080, 24), 'format must be 1920x1080 at 24fps')

    for number, (shot, (envs, cast, words)) in enumerate(zip(shots, PLAN), 1):
        sid, prompt, length = shot['shot_id'], shot['video_prompt'], shot['duration_sec']
        need(6 <= length <= 10, f'{sid}: duration outside 6-10s')
        need(all(shot[k] for k in SHOT - {'voiceover_text', 'dialogue', 'characters'}), f'{sid}: empty field')
        need(shot['expected_clip_path'] == f'raw_clips/{sid}.mp4', f'{sid}: wrong clip path')
        need(shot['characters'] == cast, f'{sid}: cast differs from the brief')
        for key in ['STYLE', 'NEGATIVE', *envs, *(LOCK[c] for c in cast)]:
            need(locks[key].rstrip('.') in prompt, f'{sid}: missing lock {key}')
        for name in LOCK.keys() - set(cast):
            need(name not in prompt, f'{sid}: absent character {name} is in the prompt')
        for word in words:
            need(word in prompt, f'{sid}: required beat missing: {word}')
        need('previous shot' not in prompt.lower(), f'{sid}: prompt is not self-contained')
        beats, clock = shot['action_beats'], 0
        for beat in beats:
            need(beat['start_sec'] == clock and beat['end_sec'] > clock, f'{sid}: beats have a gap or overlap')
            clock = beat['end_sec']
            need(beat['action'] in prompt, f'{sid}: beat is not in the prompt')
        need(clock == length, f'{sid}: beats do not fill the shot')
        if number in COLORS:
            own = prompt.replace(locks['KRON'], '')
            need(shot['elemental_color'] == COLORS[number], f'{sid}: wrong elemental color')
            for color in COLORS.values():
                need((color in own) == (color == COLORS[number]), f'{sid}: power color error: {color}')
        lines = shot['dialogue']
        need('\n'.join(f'{d["speaker"]}: {d["text"]}' for d in lines) == shot['voiceover_text'],
             f'{sid}: dialogue differs from voiceover_text')
        clock = 0
        for d in lines:
            span = d['end_sec'] - d['start_sec']
            need(d['start_sec'] >= clock and span > 0 and d['end_sec'] <= length, f'{sid}: dialogue timing is wrong')
            need(len(d['text'].split()) <= 4 * span, f'{sid}: dialogue is too fast')
            need(not d['lip_sync_required'], f'{sid}: needs lip sync')
            clock = d['end_sec']
    for number in (9, 10):
        need(not re.search(r'night|moon', shots[number - 1]['video_prompt'], re.I), f'shot_{number:02}: described as night')
    need(len({shots[n - 1]['sound_design_notes'].split('. ')[0] for n in range(7, 12)}) == 1
         and shots[6]['sound_design_notes'].startswith('SHARED PULSE'), 'shots 07-11: shared pulse sound differs')
    need([c['shot_id'] for c in plan['post_captions']] == ['shot_07'], 'only shot_07 may carry the caption')
    need(all('UTC' not in s['video_prompt'] for s in shots), 'caption text must stay out of prompts')
    betrayal = shots[4]['action_beats']
    need(next(b['end_sec'] for b in betrayal if 'dissolves completely' in b['action'])
         < next(b['start_sec'] for b in betrayal if 'drives forward' in b['action']), 'shot_05: child present at strike')
    split = shots[4]['optional_split']
    a, b = split['segments']
    need(split['split_at_sec'] == a['parent_end_sec'] == b['parent_start_sec'] == 4.5
         and a['duration_sec'] + b['duration_sec'] == shots[4]['duration_sec'] == 9, 'shot_05 split timing is wrong')
    need(a['closing_pose'] == b['opening_pose'], 'shot_05 split poses do not match')
    need(not re.search(r'child', b['video_prompt'], re.I), 'shot_05b must not mention the child')
    for seg in (a, b):
        for key in ['STYLE', 'NEGATIVE', 'ENV_RIDGE', 'HEIGHT', *(LOCK[c] for c in seg['characters'])]:
            need(locks[key].rstrip('.') in seg['video_prompt'], f'{seg["segment_id"]}: missing lock {key}')
    need(locks['KDARR_TRUE'] in b['video_prompt'] and 'skull' not in a['video_prompt'], 'true form belongs only in shot_05b')
    need(all('skull' not in s['video_prompt'] for s in shots if s['shot_id'] not in ('shot_03', 'shot_05')), 'true form outside shots 03 and 05')
    need([x['action'] for s in (a, b) for x in s['action_beats']] == [x['action'] for x in betrayal],
         'shot_05 split beats differ from the approved shot')
    if folder:
        for name, text in prompt_files(plan).items():
            path = folder / name
            need(path.is_file() and path.read_text(encoding='utf-8') == text, f'prompts/{name} is out of date; run with --sync')
    need(bool(plan['pending_decisions']), 'pending decisions are not listed')
    for number in (6, 12):
        for color in COLORS.values():
            need(color in shots[number - 1]['elemental_color'] and color in shots[number - 1]['video_prompt'],
                 f'shot_{number:02}: missing {color}')

    narrative = sum(s['duration_sec'] for s in shots)
    overlap = plan['transition_overlap_total_sec']
    final = narrative + plan['opening_title_duration_sec'] + plan['end_credits_duration_sec'] - overlap
    need(plan['narrative_duration_sec'] == narrative, 'narrative total is wrong')
    need(sum(t['overlap_sec'] for t in plan.get('transitions', [])) == overlap, 'transition total is wrong')
    need(plan['estimated_final_duration_sec'] == final, 'final duration is wrong')
    need(90 <= final <= 120, 'final duration outside 90-120s')
    need(movie == derive(plan, movie), 'movie.json is out of date; run with --sync')
    return errors


def main():
    plan = json.loads((ROOT / 'shotlist.json').read_text(encoding='utf-8'))
    path = ROOT / 'movie.json'
    movie = json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
    if '--sync' in sys.argv[1:]:
        movie = derive(plan, movie)
        path.write_text(json.dumps(movie, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        for name, text in prompt_files(plan).items():
            (ROOT / 'prompts' / name).write_text(text, encoding='utf-8')
        print('Rebuilt movie.json and prompts/ from shotlist.json')
    bible = (ROOT / 'bible/continuity.md').read_text(encoding='utf-8')
    errors = check(plan, movie, dict(re.findall(r'^> LOCK (\w+): (.+)$', bible, re.M)), ROOT / 'prompts')
    for error in errors:
        print('FAIL', error)
    if errors:
        sys.exit(1)
    print(f'PASS: 12 shots, {plan["narrative_duration_sec"]}s narrative, {plan["estimated_final_duration_sec"]}s final')


if __name__ == '__main__':
    main()
