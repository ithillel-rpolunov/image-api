import requests
import json
import base64
from pathlib import Path
from typing import Union, List
from .account import Account, AccountError

class ImageFXError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.name = "ImageFXError"

class Prompt:
    def __init__(self, prompt: str, seed: int = 0, number_of_images: int = 4,
                 generation_model: str = "IMAGEN_3_5",
                 aspect_ratio: str = "IMAGE_ASPECT_RATIO_SQUARE"):
        self.prompt = prompt
        self.seed = seed
        self.number_of_images = number_of_images
        self.generation_model = generation_model
        self.aspect_ratio = aspect_ratio

    def to_json(self):
        return json.dumps({
            "imagePrompts": [self.prompt],
            "generationModel": self.generation_model,
            "imageStyle": "IMAGE_STYLE_UNSPECIFIED",
            "aspectRatio": self.aspect_ratio,
            "seed": self.seed,
            "numberOfImages": self.number_of_images,
        })

class Image:
    def __init__(self, data: dict):
        self.media_id = data.get("mediaId")
        self.media_token = data.get("mediaToken")
        self.url = data.get("url")

    def save(self, directory: str, filename: str = None) -> Path:
        if not filename:
            filename = f"{self.media_id}.jpg"

        filepath = Path(directory) / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)

        response = requests.get(self.url)
        response.raise_for_status()

        with open(filepath, "wb") as f:
            f.write(response.content)

        return filepath

class ImageFX:
    def __init__(self, cookie: str):
        if not cookie or not cookie.strip():
            raise ImageFXError("Cookie is required and cannot be empty")
        self.account = Account(cookie)

    def generate_image(self, prompt: Union[str, Prompt], retries: int = 0) -> List[Image]:
        if isinstance(prompt, str):
            if not prompt.strip():
                raise ImageFXError("Prompt cannot be empty")
            prompt = Prompt(prompt)

        if not isinstance(prompt, Prompt):
            raise ImageFXError("Provided prompt is not an instance of Prompt")

        headers = self.account.get_auth_headers()

        try:
            response = requests.post(
                "https://aisandbox-pa.googleapis.com/v1:runImageFx",
                headers=headers,
                data=prompt.to_json()
            )
            response.raise_for_status()

            json_response = response.json()
            generated_images_data = json_response.get("imagePanels", [{}])[0].get("generatedImages")

            if not generated_images_data:
                raise ImageFXError("Server responded with empty images")

            return [Image(data) for data in generated_images_data]

        except requests.exceptions.RequestException as e:
            if retries > 0:
                print("[!] Failed to generate image. Retrying...")
                return self.generate_image(prompt, retries - 1)
            raise ImageFXError(f"Failed to generate image: {e}")

    def get_image_from_id(self, image_id: str) -> Image:
        if not image_id or not image_id.strip():
            raise ImageFXError("Image ID is required and cannot be empty")

        headers = self.account.get_auth_headers()
        params = {"input": json.dumps({"json": {"mediaKey": image_id}})}

        try:
            response = requests.get(
                "https://labs.google/fx/api/trpc/media.fetchMedia",
                headers=headers,
                params=params,
            )
            response.raise_for_status()

            parsed_response = response.json()
            requested_image_data = parsed_response.get("result", {}).get("data", {}).get("json", {}).get("result", {}).get("image")

            if not requested_image_data:
                raise ImageFXError("Server responded with empty image")

            return Image(requested_image_data)

        except requests.exceptions.RequestException as e:
            raise ImageFXError(f"Failed to fetch image: {e}")

    def generate_captions_from_image(self, image_path: str, image_type: str, count: int = 1) -> List[str]:
        if not Path(image_path).exists():
            raise ImageFXError(f"Image doesn't exist at path: {image_path}")

        with open(image_path, "rb") as f:
            base64_encoded_image = base64.b64encode(f.read()).decode("utf-8")

        base64_encoded_image = f"data:image/{image_type.lower()};base64,{base64_encoded_image}"

        headers = self.account.get_auth_headers()

        body = {
            "json": {
                "clientContext": {"sessionId": ";1758297717089", "workflowId": ""},
                "captionInput": {
                    "candidatesCount": count,
                    "mediaInput": {
                        "mediaCategory": "MEDIA_CATEGORY_SUBJECT",
                        "rawBytes": base64_encoded_image,
                    },
                },
            }
        }

        try:
            response = requests.post(
                "https://labs.google/fx/api/trpc/backbone.captionImage",
                headers=headers,
                json=body
            )
            response.raise_for_status()

            parsed_response = response.json()
            image_captions = parsed_response.get("result", {}).get("data", {}).get("json", {}).get("result", {}).get("candidates")

            if not image_captions:
                raise ImageFXError(f"Image caption was not in the response: {response.text}")

            return [caption["output"] for caption in image_captions]

        except requests.exceptions.RequestException as e:
            raise ImageFXError(f"Failed to fetch image captions: {e}")
