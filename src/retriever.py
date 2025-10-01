import os, json, argparse
import numpy as np
from typing import List, Dict
from sentence_transformers import SentenceTransformer
import faiss
from rich import print, box
from rich.table import Table
from .utils import load_config

def load_index(index_dir: str):
    faiss_path = os.path.join(index_dir, "faiss.index")
    meta_path = os.path.join(index_dir, "meta.jsonl")
    if not (os.path.exists(faiss_path) and os.path.exists(meta_path)):
        raise FileNotFoundError("Índice no encontrado. Ejecutá 'python -m src.indexer' primero.")

    index = faiss.read_index(faiss_path)
    metas = []
    with open(meta_path, "r", encoding="utf-8") as f:
        for line in f:
            metas.append(json.loads(line))
    return index, metas

def top_k_search(query: str, k: int, cfg: dict) -> List[Dict]:
    index, metas = load_index(cfg.get("index_dir", "./index"))
    model_name = cfg.get("embedding_model", "BAAI/bge-small-en-v1.5")
    model = SentenceTransformer(model_name)
    q_emb = model.encode([query], normalize_embeddings=True)

    D, I = index.search(np.array(q_emb, dtype=np.float32), k)
    out = []
    for score, idx in zip(D[0], I[0]):
        if idx == -1: continue
        doc = metas[idx]
        out.append({"score": float(score), **doc})
    return out

def print_results(rows: List[Dict], title: str = "Resultados"):
    table = Table(title=title, box=box.SIMPLE_HEAD)
    table.add_column("Score", justify="right", width=8)
    table.add_column("Clase.Método", width=40)
    table.add_column("Archivo", width=60)
    table.add_column("Líneas", width=12)
    for r in rows:
        meta = r["meta"]
        where = f'{meta["filepath"]}'
        lines = f'{meta["start_line"]}-{meta["end_line"]}'
        cm = f'{meta["class_name"]}.{meta["method_name"]}'
        table.add_row(f'{r["score"]:.3f}', cm, where, lines)
    print(table)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", type=str, help="Pregunta/consulta")
    ap.add_argument("--k", type=int, default=8)
    args = ap.parse_args()

    cfg = load_config()
    rows = top_k_search(args.query, args.k, cfg)
    if not rows:
        print("[red]Sin resultados[/red]"); return
    print_results(rows, title=f"Top {len(rows)} • {args.query}")

if __name__ == "__main__":
    main()
