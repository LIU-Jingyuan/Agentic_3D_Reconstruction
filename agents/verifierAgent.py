from agents.baseAgent import baseAgent
from utils.image import get_image_base64

class verifierAgent(baseAgent):
    def __init__(self, target_img_path):
        super().__init__()

        self.base64_img_target = get_image_base64(target_img_path)

        self.prompt = """
        You review a Blender scene reconstructed from a reference image.

        Compare the TARGET image with the CURRENT RENDER.
        Judge the visual match from the images.
        Use the supplied scene code to identify concrete edits.

        Prioritize camera framing and overall object arrangement.
        Then consider the main object silhouettes.
        Discuss surface appearance or lighting when those differences matter.

        Identify at most two important mismatches.
        Explain the visible evidence for each mismatch.
        Recommend a specific edit to the current program.
        Preserve parts of the scene that already match.

        Do not assume hidden geometry is correct from a single view.
        Do not write a complete replacement program.

        Return your response under these labels:
        Visual differences:
        Suggested edits:
        """

    def verify_scene(self, rendered_img_path, scene_code):
        base64_img_rendered = get_image_base64(rendered_img_path)

        response = self.client.responses.create(
            model=self.model,
            instructions=self.prompt,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": "TARGET image:"},
                        {"type": "input_image", "image_url": self.base64_img_target},
                        {"type": "input_text", "text": "CURRENT RENDER:"},
                        {"type": "input_image", "image_url": base64_img_rendered},
                        {
                            "type": "input_text",
                            "text": (
                                    "Scene program used for this rendering:\n"
                                    + scene_code
                            ),
                        },
                    ],
                }
            ],
        )

        if response.status != "completed":
            raise RuntimeError(
                f"Verification did not complete: {response.status}"
            )

        feedback = response.output_text.strip()
        if not feedback:
            raise RuntimeError("The verifier returned no feedback.")

        return feedback