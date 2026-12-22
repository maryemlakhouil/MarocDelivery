import time

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Faux LLM (tests)")


@app.post("/v1/chat/completions")
def chat(body: dict):
    system = body["messages"][0]["content"]
    user = body["messages"][-1]["content"]

    if "TEST_ERREUR" in user:
        raise HTTPException(status_code=500, detail="panne simulée")
    if "TEST_LENT" in user:
        time.sleep(10) 

    reponse = f"[FAUX LLM]\nQuestion : {user}\n\nPrompt système reçu :\n{system}"
    return {"choices": [{"message": {"role": "assistant", "content": reponse}}]}