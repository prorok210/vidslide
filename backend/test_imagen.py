import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

client = genai.Client()
try:
    result = client.models.generate_images(
        model='imagen-3.0-generate-002',
        prompt='A futuristic city with flying cars',
        config=dict(
            number_of_images=1,
            aspect_ratio="16:9",
        )
    )
    print("Success:", len(result.generated_images))
    print(type(result.generated_images[0].image.image_bytes))
except Exception as e:
    print("Error:", e)
