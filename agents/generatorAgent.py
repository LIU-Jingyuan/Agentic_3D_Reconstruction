import json
import os
import subprocess
from pathlib import Path
from datetime import datetime

from agents.baseAgent import baseAgent
from utils.image import get_image_base64

class generatorAgent(baseAgent):
    def __init__(self, target_img_path, blender):
        super().__init__()

        self.base64_img_target = get_image_base64(target_img_path)

        self.project_root = Path(__file__).resolve().parents[1]
        self.skill_paths = {
            "camera-matching": self.project_root / "skills" / "camera-matching" / "SKILL.md",
        }
        self.blender = blender
        self.output_dir = (
                self.project_root
                / "results"
                / datetime.now().strftime("%Y-%m-%d_%H-%M-%S_%f")
        )
        self.output_dir.mkdir(parents=True, exist_ok=False)
        self.attempt_count = 0

        self.prompt = """
        Reconstruct the visible scene in the supplied target image.
        Begin with a coarse reconstruction using simple mesh primitives.

        Use read_skill to load relevant guidance before writing scene code.
        The available skills are described in that tool.
        Read a skill once; its instructions remain in the conversation.
        After reading a skill, continue with execute_and_render.

        Submit each complete scene program through execute_and_render.
        Request exactly one tool call per response.
        After rendering, wait for verifier feedback before revising.
        Repair execution errors first.
        Preserve parts that already match the target.

        Requirements for the scene program:
        - Import bpy and any required standard Blender modules.
        - Start with bpy.ops.wm.read_factory_settings(use_empty=True).
        - Create actual 3D geometry.
        - Give the main objects meaningful names.
        - Use node-based materials.
        - Create suitable lighting.
        - Create exactly one camera named ReferenceCamera.
        - Assign it to bpy.context.scene.camera.
        - Match the reference image's framing and projection.
        - Let the external wrapper render and save files.
        - Do not use external assets or install packages.

        Pass the complete program in the code argument without Markdown fences.

        Return plain text only when you finish, as a short summary.
        Describe any remaining visual mismatches.
        """

        self.tools = [{
            "type": "function",
            "name": "execute_and_render",
            "description": (
                "Execute a complete Blender scene program and render it. "
                "Return the render path or execution errors."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "The complete Blender Python program.",
                    },
                },
                "required": ["code"],
                "additionalProperties": False,
            },
        }, {
            "type": "function",
            "name": "read_skill",
            "description": (
                "Read a skill's instructions before applying them. "
                "Available skill: camera-matching - use when choosing the "
                "initial camera or correcting framing and perspective "
                "from the target image and verifier feedback."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "enum": list(self.skill_paths),
                        "description": "The skill to read.",
                    },
                },
                "required": ["name"],
                "additionalProperties": False,
            },
        }]

        self.history = [{
            "role": "user",
            "content": [
                {
                    "type": "input_image",
                    "image_url": get_image_base64(target_img_path),
                },
                {
                    "type": "input_text",
                    "text": "Reconstruct this scene.",
                },
            ],
        }]

    def execute_and_render(self, code):
        code = code.strip()

        if code.startswith("```"):
            lines = code.splitlines()
            if len(lines) < 2 or lines[-1].strip() != "```":
                raise ValueError("The program contains an incomplete code fence.")
            code = "\n".join(lines[1:-1]).strip()

        if not code:
            raise ValueError("The scene program is empty.")

        render_path = self.output_dir / f"{self.attempt_count:05d}.png"
        self.attempt_count += 1
        scene_path = self.output_dir / "_scene.py"

        try:
            scene_path.write_text(code + "\n", encoding="utf-8")

            paths = {
                "renderer": self.project_root / "utils" / "render_scene.py",
                "scene": scene_path,
                "render": render_path,
            }

            env = os.environ.copy()
            env["RENDER_DEVICE"] = "CUDA"

            command = [
                self.blender,
                "--background",
                "--factory-startup",
                "--python-exit-code", "1",
                "--python", paths["renderer"],
                "--",
                paths["scene"],
                paths["render"],
                "512", "512",
            ]

            result = subprocess.run(
                command,
                cwd=self.project_root,
                env=env,
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
            )
        finally:
            scene_path.unlink(missing_ok=True)

        print(result.stdout, end="", flush=True)

        if result.returncode != 0:
            return {
                "status": "retry",
                "feedback": (
                    f"Blender exited with code {result.returncode}.\n"
                    f"{result.stdout}"
                ),
            }

        if not render_path.is_file():
            return {
                "status": "retry",
                "feedback": "Blender did not produce the expected render.",
            }

        return {
            "status": "rendered",
            "code": code,
            "render_path": str(render_path),
        }


    def step(self, feedback=None):
        if feedback is not None:
            self.history.append({
                "role": "user",
                "content": feedback,
            })

        # Skill reads continue here; only a rendered candidate goes to the verifier.
        for _ in range(5):
            response = self.client.responses.create(
                model=self.model,
                instructions=self.prompt,
                input=self.history,
                tools=self.tools,
                tool_choice="auto",
            )

            if response.status != "completed":
                raise RuntimeError(
                    f"Generator response did not complete: {response.status}"
                )

            self.history.extend(response.output)

            calls = [
                item for item in response.output
                if item.type == "function_call"
            ]

            if not calls:
                message = response.output_text.strip()
                if not message:
                    raise RuntimeError("Generator returned no action or message.")

                return {"status": "done", "message": message}

            # Verification must happen between successive render attempts.
            if len(calls) > 1:
                result = {
                    "status": "retry",
                    "feedback": (
                        "Request exactly one tool call per response. "
                        "None of these calls were executed."
                    ),
                }

                for call in calls:
                    self.history.append({
                        "type": "function_call_output",
                        "call_id": call.call_id,
                        "output": json.dumps(result),
                    })

                return result

            call = calls[0]

            try:
                arguments = json.loads(call.arguments)
                if not isinstance(arguments, dict):
                    raise ValueError("Tool arguments must be an object.")

                if call.name == "read_skill":
                    if set(arguments) != {"name"}:
                        raise ValueError("Expected an object containing only 'name'.")

                    name = arguments["name"]
                    if not isinstance(name, str) or name not in self.skill_paths:
                        raise ValueError("Unknown skill name. Use a listed skill.")

                    attempt = {
                        "status": "skill_loaded",
                        "name": name,
                        "instructions": self.skill_paths[name].read_text(encoding="utf-8"),
                    }
                    print(f"Loaded skill: {name}", flush=True)

                elif call.name == "execute_and_render":
                    if set(arguments) != {"code"}:
                        raise ValueError("Expected an object containing only 'code'.")

                    code = arguments["code"]
                    if not isinstance(code, str) or not code.strip():
                        raise ValueError("'code' must be a nonempty string.")

                    attempt = self.execute_and_render(code)

                else:
                    raise ValueError(f"Unknown tool: {call.name}")

            except (ValueError, TypeError, OSError, subprocess.SubprocessError) as exc:
                attempt = {
                    "status": "retry",
                    "feedback": f"{type(exc).__name__}: {exc}",
                }

            # The complete code is already recorded in the model's tool call.
            tool_output = {
                key: value
                for key, value in attempt.items()
                if key != "code"
            }

            self.history.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(tool_output),
            })

            if call.name == "read_skill":
                continue

            return attempt

        limit_feedback = (
            "Reached the limit of 5 tool turns without a render. "
            "Call execute_and_render next, or return a final summary if finished."
        )
        self.history.append({
            "role": "user",
            "content": limit_feedback,
        })
        return {"status": "retry", "feedback": limit_feedback}

