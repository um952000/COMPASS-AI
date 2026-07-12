import requests, base64, json
# retrieval/ollama_client.py — add at the top
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

OLLAMA_BASE = 'http://localhost:11434/api'
CHAT_MODEL = 'llama3'
VISION_MODEL = 'llava'

def describe_image(image_bytes: bytes, context_hint: str = '')->str:
    """ Send an immage to llava and get a text description back. """
    b64 = base64.standard_b64encode(image_bytes).decode('utf-8')
    prompt = (
        f"This image is a form of document"
        f"{(' about ' + context_hint) if context_hint else ''}"
        f"Describe it in detail: what it shows, any visible text or numbers,"
        "and the key takeaways from it. If it is a chart, describe the trend,"
        "if it is a digram, describe the structure."
        "Describe only the description of the image, no preamble"
    )

    resp = requests.post(f"{OLLAMA_BASE}/generate", json={
        'model': VISION_MODEL,
        'prompt': prompt,
        'images': [b64],
        'stream': False
    },timeout = 120,
      verify=False
    )

    resp.raise_for_status()
    return resp.json()['response'].strip()

def chat(context:str, question:str) -> str:
    """Ask llama3 a question in the context of a document and get an answer back."""
    prompt = (
        "Answer the question using only the context below "
        "Cite sources by the [N] numbers shown"
        "If the answer is not contained within the context below, say so. \n\n"
        f"context: \n{context}\n\n Question: {question}"
    )

    # prompt = (
    #     "Answer the question according to the context below"
    #     "Cite sources by the [N] numbers shown"
    #     "If the answer is not contained within the context below, you can use your some general knowledge to give the answer but do not give irrelevant answer \n\n"
    #     f"context: \n{context}\n\n Question: {question}"
    # )
    
    # post request to the local ollama server to get the answer
    resp = requests.post(f"{OLLAMA_BASE}/generate", json={
        'model': CHAT_MODEL,
        'prompt': prompt,
        'stream': False
    }, timeout=180, verify=False)

    resp.raise_for_status()
    return resp.json()['response'].strip()