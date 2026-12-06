import os
from openai import OpenAI

from utils.image import get_image_base64

class baseAgent():
    def __init__(self):
        self.client = OpenAI(api_key=os.environ.get('DEEPSEEK_API_KEY'), base_url="https://api.deepseek.com")

    def QA(self, messages):
        response = self.client.responses.create(
            model="deepseek-flash",
            input=messages,
            extra_body={"thinking": {"type": "enabled"}},
        )
        return response.output_text

    def image_reasoning(self, image_path):
        base64_img = get_image_base64(image_path)

        response = self.client.responses.create(
            model="deepseek-flash",
            input=[{
                "role": "user",
                "content": [
                    {"type": "input_image", "image_url": base64_img},
                    {"type": "input_text", "text": "What does this image show?"},
                ],
            }],
        )
        return response.output_text


