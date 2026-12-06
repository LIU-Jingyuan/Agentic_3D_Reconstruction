from agent.baseAgent import baseAgent
from utils.image import get_image_base64

class generatorAgent(baseAgent):
    def __init__(self, target_img_path):
        super().__init__()

        self.base64_img_target = get_image_base64(target_img_path)

        self.prompt = """
                Write a complete Blender Python program that reconstructs the visible
                scene in the supplied image.

                Aim for a coarse reconstruction whose camera view resembles the image.
                Use simple mesh primitives for this first attempt.
                When a previous attempt is supplied, revise that program using the feedback.
                Preserve parts that already match the target.
                For execution failures, repair the reported error first.
                Always return the complete updated program, not a patch.

                Requirements:
                - Import bpy and any required standard Blender modules.
                - Start with bpy.ops.wm.read_factory_settings(use_empty=True).
                - Create actual 3D geometry rather than displaying the input image.
                - Give the main objects meaningful names.
                - Use node-based materials.
                - Create suitable lighting.
                - Create exactly one camera named ReferenceCamera.
                - Assign that camera to bpy.context.scene.camera.
                - Choose its position and projection to match the reference image.
                - Do not render or save files; an external wrapper handles those actions.
                - Do not use external assets or install packages.

                Return only executable Python code.
                Do not include Markdown fences or explanatory prose.
                """

    def scene_from_image(self, previous=None):

        content = [
            {"type": "input_image", "image_url": self.base64_img_target},
            {"type": "input_text", "text": self.prompt},
        ]
        if previous is not None:
            content.append({
                "type": "input_text",
                "text": (
                    f"Previous scene program:\n{previous['code']}\n\n"
                    f"Feedback on this attempt:\n{previous['feedback']}"
                ),
            })

        print("Generator: sending image to the API...", flush=True)
        response = self.client.responses.create(
            model="deepseek-flash",
            input=[
                {
                    "role": "user",
                    "content": content,
                }
            ],
        )

        scene_code = response.output_text.strip()
        if not scene_code:
            raise RuntimeError("The generator returned no scene code.")

        return scene_code
