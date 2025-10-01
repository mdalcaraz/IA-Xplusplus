import os, json, argparse, subprocess, sys
from typing import List, Dict
from rich import print
from .utils import load_config
from .retriever import top_k_search

def build_prompt(system_path: str, query: str, contexts: List[Dict]) -> str:
    system_txt = ""
    if os.path.exists(system_path):
        with open(system_path, "r", encoding="utf-8") as f:
            system_txt = f.read().strip()
    ctx_blocks = []
    for i, c in enumerate(contexts, start=1):
        m = c["meta"]
        header = f'[[{m["filepath"]}:{m["start_line"]}-{m["end_line"]}]]  {m["class_name"]}.{m["method_name"]} :: {m["signature"]}'
        body = c["text"]
        ctx_blocks.append(f"#### Contexto {i}\n{header}\n\n```\n{body}\n```")
    ctx_str = "\n\n".join(ctx_blocks)
    user = f"""Pregunta:\n{query}\n\nUsa los Contextos como primera fuente. Si falta algo, explicitá qué falta y sugerí dónde buscar en el AOT."""
    prompt = f"<<SYSTEM>>\n{system_txt}\n<<CONTEXT>>\n{ctx_str}\n<<USER>>\n{user}"
    return prompt

def run_ollama(model: str, prompt: str, temperature: float, max_tokens: int) -> str:
    import subprocess
    try:
        # Ollama 0.12+ usa `run` (no `generate`).
        # Lee el prompt desde STDIN y devuelve el texto en STDOUT.
        proc = subprocess.run(
            ["ollama", "run", "--keepalive", "10m", model],
            input=prompt.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=600
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.decode("utf-8", errors="ignore"))
        return proc.stdout.decode("utf-8", errors="ignore")
    except FileNotFoundError:
        raise RuntimeError("Ollama no está instalado o no está en PATH.")


def run_llama_cpp(model_path: str, prompt: str, temperature: float, max_tokens: int) -> str:
    try:
        from llama_cpp import Llama
    except Exception as e:
        raise RuntimeError("Falta 'llama-cpp-python'. Instalalo con pip.") from e
    llm = Llama(model_path=model_path, n_ctx=8192, n_gpu_layers=35, logits_all=False)
    out = llm(prompt, temperature=temperature, max_tokens=max_tokens, stop=["</s>"])
    return out["choices"][0]["text"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", type=str)
    ap.add_argument("--k", type=int, default=6)
    args = ap.parse_args()

    cfg = load_config()
    top = top_k_search(args.query, args.k, cfg)
    if not top:
        print("[red]Sin resultados[/red]"); return
    back = cfg.get("llm", {}).get("backend", "none")
    model = cfg.get("llm", {}).get("model", "")
    temp = float(cfg.get("llm", {}).get("temperature", 0.2))
    max_tks = int(cfg.get("llm", {}).get("max_tokens", 800))

    system_path = os.path.join("prompt", "system_prompt.txt")
    prompt = build_prompt(system_path, args.query, top)

    if back == "ollama":
        ans = run_ollama(model, prompt, temp, max_tks)
    elif back == "llama_cpp":
        ans = run_llama_cpp(model, prompt, temp, max_tks)
    else:
        print("[yellow]LLM deshabilitado (llm.backend=none). Mostrando solo contextos recuperados.[/yellow]")
        print(prompt)
        return

    print("\n[bold]Respuesta:[/bold]\n")
    print(ans)

if __name__ == "__main__":
    main()
