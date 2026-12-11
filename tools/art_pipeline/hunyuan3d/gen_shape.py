"""Generate an untextured shape with Hunyuan3D-2 from prepared views.

Multiview (Hunyuan3D-2mv):  python gen_shape.py mv  <views_dir> <out.glb> front=front_mirrored.png left=left.png [back=back.png]
Single image (Hunyuan3D-2): python gen_shape.py one <views_dir> <out.glb> hero.png

Models load from HY3DGEN_MODELS (D:\\ZiptideAI\\models). Prints time, faces, and peak GPU memory.
"""
import os
import sys
import time

import torch
from PIL import Image

os.environ.setdefault("HY3DGEN_MODELS", r"D:\ZiptideAI\models")
from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline  # noqa: E402


def main() -> int:
    mode, views_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]
    steps = int(os.environ.get("HY_STEPS", "50"))
    octree = int(os.environ.get("HY_OCTREE", "380"))
    seed = int(os.environ.get("HY_SEED", "12345"))

    if mode == "mv":
        image = {}
        for arg in sys.argv[4:]:
            key, file = arg.split("=", 1)
            image[key] = Image.open(os.path.join(views_dir, file)).convert("RGBA")
        repo, sub = "tencent/Hunyuan3D-2mv", os.environ.get("HY_SUBFOLDER", "hunyuan3d-dit-v2-mv")
    else:
        image = Image.open(os.path.join(views_dir, sys.argv[4])).convert("RGBA")
        repo, sub = "tencent/Hunyuan3D-2", os.environ.get("HY_SUBFOLDER", "hunyuan3d-dit-v2-0")

    torch.cuda.reset_peak_memory_stats()
    pipeline = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(repo, subfolder=sub, variant="fp16")
    start = time.time()
    mesh = pipeline(
        image=image,
        num_inference_steps=steps,
        octree_resolution=octree,
        num_chunks=20000,
        generator=torch.manual_seed(seed),
        output_type="trimesh",
    )[0]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    mesh.export(out)
    print(f"done {out}: {time.time() - start:.0f}s, faces={len(mesh.faces)}, verts={len(mesh.vertices)}, "
          f"peak_gpu={torch.cuda.max_memory_allocated() / 2**30:.1f} GB ({repo}/{sub}, steps={steps}, octree={octree})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
