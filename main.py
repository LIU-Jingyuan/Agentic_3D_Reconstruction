import os
import argparse
from pathlib import Path

from agents.generatorAgent import generatorAgent
from agents.verifierAgent import verifierAgent


def run(args):

    project_root = Path(__file__).resolve().parent
    image_path = (project_root / args.image_path).resolve()

    generator = generatorAgent(str(image_path), args.blender)
    verifier = verifierAgent(str(image_path))
    feedback = None

    ## start the loop
    for step_index in range(args.max_rounds):
        print(f"\nGenerator step {step_index}", flush=True)

        attempt = generator.step(feedback)
        feedback = None

        if attempt["status"] == "done":
            print(attempt["message"], flush=True)
            break

        if attempt["status"] == "retry":
            print(attempt["feedback"], flush=True)
            continue

        critique = verifier.verify_scene(
            attempt["render_path"],
            attempt["code"],
        )

        feedback = (
            f"Verifier feedback for {attempt['render_path']}:\n"
            f"{critique}"
        )
        print(feedback, flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description="Agentic 3D Scene Reconstruction")
    parser.add_argument("--image_path", type=str, default="./imgs/cornell_box.png", help="The path to the input image.")
    parser.add_argument("--blender", default="blender", help="Blender executable for scene renders.")
    parser.add_argument("--max_rounds", type=int, default=50, help="Maximum number of reconstruction attempts.")

    args = parser.parse_args()
    run(args)