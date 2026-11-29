from vllm import LLM
def serve_engine():
    return LLM(model='mistralai/Mistral-7B-Instruct-v0.3', quantization='bitsandbytes')