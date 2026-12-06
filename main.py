import os
import argparse
import subprocess
from pathlib import Path

from agent.generatorAgent import generatorAgent
from agent.verifierAgent import verifierAgent

def run(args):

    project_root = Path(__file__).resolve().parent
    image_path = (project_root / args.image_path).resolve()
    renderer_path = project_root / "blender" / "render_scene.py"
    scene_path = project_root / "blender" / "scene_code.py"
    output_dir = project_root / "runs" / "manual"

    env = os.environ.copy()
    env["VIGA_DEVICE"] = "CUDA"

    generator = generatorAgent(str(image_path))
    verifer = verifierAgent(str(image_path))
    previous = None

    ## start the loop
    for round_index in range(args.max_rounds):
        render_path = output_dir / f"{round_index:05d}.png"
        scene_code = generator.scene_from_image(previous).strip()

        # Remove a single surrounding Markdown fence if the model included one.
        if scene_code.startswith("```"):
            lines = scene_code.splitlines()
            if len(lines) < 2 or lines[-1].strip() != "```":
                raise ValueError("The response contains an incomplete code fence.")
            scene_code = "\n".join(lines[1:-1]).strip()

        scene_path.write_text(scene_code + "\n", encoding="utf-8")
        print(f"Scene program saved to: {scene_path}", flush=True)

        command = [
            args.blender,
            "--background",
            "--factory-startup",
            "--python-exit-code", "1",
            "--python", str(renderer_path),
            "--",
            str(scene_path),
            str(render_path),
            "512", "512",
        ]

        result = subprocess.run(
            command,
            cwd=project_root,
            env=env,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )

        print(result.stdout, end="", flush=True)

        if result.returncode != 0:
            feedback = (
                f"Blender execution failed with exit code {result.returncode}.\n"
                f"{result.stdout}"
            )
            previous = {
                "code": scene_code,
                "status": "execution_failed",
                "feedback": feedback,
            }
            print(f"Blender execution failed with exit code {result.returncode}.", flush=True)
            continue

        feedback = verifer.verify_scene(str(render_path), scene_code)

        previous = {
            "code": scene_code,
            "status": "rendered",
            "render_path": str(render_path),
            "feedback": feedback,
        }


if __name__=='__main__':
    parser = argparse.ArgumentParser(description="Agentic 3D Scene Reconstruction")
    parser.add_argument("--image_path", type=str, default="./imgs/art_cropped.png", help="The path to the input image.")
    parser.add_argument("--blender", type=str, default="blender", help="Blender executable for scene renders.")
    parser.add_argument("--max_rounds", type=int, default=50, help="Maximum number of reconstruction attempts.")

    args = parser.parse_args()
    run(args)