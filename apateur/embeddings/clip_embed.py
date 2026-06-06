import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

MODEL_NAME = "openai/clip-vit-base-patch32" #model's address on HuggingFace


# Load once at import. First run downloads ~600MB of weights, then caches.
_model = CLIPModel.from_pretrained(MODEL_NAME) #download this trained model. First run fetches 600mb weights
_processor = CLIPProcessor.from_pretrained(MODEL_NAME) #Model and processor come as a matched pair so always load both\
_model.eval() #switch to using mode (evaluation mode), not training.


def embed_image(path):
    """Turn one image into a 512-dim style vector (a normalized list of floats)."""
    image = Image.open(path).convert("RGB") #clip expects 3 channels so switch to RGB. Some jpeg has 1 channel or 4
    inputs = _processor(images=image, return_tensors="pt") #return input as Pytorch tensors
    #a tensor is multi dim array of numbers

    with torch.no_grad():                       # no gradients — we're not training
        output = _model.get_image_features(**inputs) ##getting the actual 512 number vectors
        features = output.pooler_output if hasattr(output, "pooler_output") else output 

    # Normalize to unit length so cosine similarity works cleanly later.
    features = features / features.norm(dim=-1, keepdim=True)
    return features[0].tolist()                 # 512 floats


if __name__ == "__main__":
    import sys, os
    path = sys.argv[1] if len(sys.argv) > 1 else None
    if not path:
        # grab the first image in data/images as a test
        folder = r"data\images"
        path = os.path.join(folder, os.listdir(folder)[0])
    vec = embed_image(path)
    print(f"Embedded {path}")
    print(f"Vector length: {len(vec)}")
    print(f"First 5 numbers: {vec[:5]}")