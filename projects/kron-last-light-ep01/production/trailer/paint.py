"""Redraw images from references with FLUX.2 klein 4B (Apache 2.0) on the CPU.  python paint.py JOBS.json
JOBS: [{"out": "a.png", "refs": ["x.png"], "prompt": "...", "size": [768, 1536], "seed": 1}]"""
import gc, json, os, sys, time
import torch
from PIL import Image
from diffusers import Flux2KleinPipeline, Flux2Transformer2DModel, AutoencoderKLFlux2
from transformers import Qwen3ForCausalLM
M = os.environ['KRON_WORK'] + '/fx/m'; T = torch.bfloat16; torch.set_num_threads(4)
jobs = json.load(open(sys.argv[1])); t = time.time()
say = lambda *a: print(f'{time.time() - t:.0f}s', *a, flush=True)
te = Qwen3ForCausalLM.from_pretrained(M + '/text_encoder', dtype=T)            # one model in memory at a time: 15 GB machine
p = Flux2KleinPipeline.from_pretrained(M, text_encoder=te, transformer=None, vae=None, torch_dtype=T)
with torch.inference_mode():
    emb = [p.encode_prompt(prompt=j['prompt'], device='cpu')[0].clone() for j in jobs]
say('prompts read'); del p, te; gc.collect()
p = Flux2KleinPipeline.from_pretrained(M, text_encoder=None, torch_dtype=T); say('model loaded')
for j, e in zip(jobs, emb):
    w, h = j['size']; refs = [Image.open(r).convert('RGB') for r in j.get('refs', [])]
    im = p(image=refs or None, prompt_embeds=e, width=w, height=h, num_inference_steps=j.get('steps', 4), guidance_scale=1.0, generator=torch.Generator().manual_seed(j['seed'])).images[0]
    im.save(j['out']); say(j['out'])
