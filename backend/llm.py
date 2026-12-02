
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:1.5b"


def generate_answer(question: str, context: str):

    prompt = f"""
You are an Enterprise AI Knowledge Assistant.

Answer the user's question using ONLY the provided document context.

Rules:
1. Do not invent information.
2. If the answer is not present in the context, clearly say:
   "The uploaded documents do not contain enough information to answer this question."
3. Give clear and professional answers.
4. Use bullet points when helpful.

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False
            },
            timeout=180
        )

        response.raise_for_status()

        return response.json()["response"].strip()

    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Cannot connect to Ollama. Make sure Ollama is running."
        )

    except requests.exceptions.Timeout:
        raise RuntimeError(
            "The AI model took too long to respond. Please try again."
        )

    except requests.exceptions.RequestException:
        raise RuntimeError(
            "There was a problem communicating with Ollama."
        )
