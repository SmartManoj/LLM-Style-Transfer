import os
from google import genai
from PIL import Image
from io import BytesIO

API_KEY=os.environ.get("GEMINI_API_KEY")
# -----------------

# Configure the client with your API key
client = genai.Client(api_key=API_KEY)

# The text prompt for image generation
prompt = "Transfer the facial hair style from style.png to input.png. Apply: thick mustache connecting to wide sideburns (ghirda) with no gap, completely clean-shaven chin and jaw area. Mustache and sideburns must form one continuous pattern. Remove all beard from chin area."

print("Generating image...")

# Load the source images
with open('style.png', 'rb') as f:
    style_image_data = f.read()

with open('input.png', 'rb') as f:
    input_image_data = f.read()

# Call the API to generate the image with style transfer
response = client.models.generate_content(
    model="gemini-2.5-flash-image-preview",
    contents=[
        prompt,
        genai.types.Part(
            inline_data={
                "mime_type": "image/png",
                "data": style_image_data
            }
        ),
        genai.types.Part(
            inline_data={
                "mime_type": "image/png", 
                "data": input_image_data
            }
        )
    ],
    config={
        "seed": 42
    }
)

image_parts = [
    part.inline_data.data
    for part in response.candidates[0].content.parts
    if part.inline_data
]
 
if image_parts:
    image = Image.open(BytesIO(image_parts[0]))
    output_filename = 'output_with_style.png'
    image.save(output_filename)
    print(f"Image saved as '{output_filename}'")
    
    # Check if input and output are the same
    input_image = Image.open('input.png')
    output_image = Image.open(output_filename)
    
    # Compare images by converting to RGB and comparing pixel data
    if input_image.size == output_image.size:
        input_rgb = input_image.convert('RGB')
        output_rgb = output_image.convert('RGB')
        
        # Compare pixel by pixel
        pixels_different = 0
        total_pixels = input_rgb.size[0] * input_rgb.size[1]
        
        for x in range(input_rgb.size[0]):
            for y in range(input_rgb.size[1]):
                if input_rgb.getpixel((x, y)) != output_rgb.getpixel((x, y)):
                    pixels_different += 1
        
        similarity_ratio = (total_pixels - pixels_different) / total_pixels
        
        if similarity_ratio > 0.95:  # 95% similar
            print(f"WARNING: Input and output are {similarity_ratio:.2%} similar. Stopping process.")
            exit(0)
        else:
            print(f"Images are {similarity_ratio:.2%} similar - proceeding with verification.")
    
    # Verification prompt
    verify_prompt = "Analyze this image and verify: 1) Mustache connects seamlessly to sideburns (ghirda) with no gap, 2) Clean-shaven chin area, 3) Continuous facial hair pattern. Rate each aspect 1-10 and provide overall score."
    
    print("Verifying generated image...")
    verify_response = client.models.generate_content(
        model="gemini-2.5-flash-image-preview",
        contents=[
            verify_prompt,
            genai.types.Part(
                inline_data={
                    "mime_type": "image/png",
                    "data": image_parts[0]
                }
            )
        ],
    )
    
    print("Verification result:")
    print(verify_response.candidates[0].content.parts[0].text)