import os, json, pickle
from typing import List
from sentence_transformers import SentenceTransformer
import faiss
from rich import print
from .utils import load_config, ensure_dir, glob_many
from .parser_xpp import parse_xpp_file

def build_corpus(filepaths: List[str]) -> List[dict]:
    corpus = []
    for fp in filepaths:
        try:
            arts = parse_xpp_file(fp)
            for a in arts:
                corpus.append({
                    "id": a.id,
                    "text": a.to_search_text(),
                    "meta": {
                        "type": a.type,
                        "class_name": a.class_name,
                        "method_name": a.method_name,
                        "signature": a.signature,
                        "modifiers": a.modifiers,
                        "filepath": a.filepath,
                        "start_line": a.start_line,
                        "end_line": a.end_line,
                    }
                })
        except Exception as e:
            print(f"[yellow]WARN[/yellow] no se pudo parsear {fp}: {e}")
    return corpus

def main():
    cfg = load_config()
    index_dir = cfg.get("index_dir", "./index")
    ensure_dir(index_dir)

    globs = cfg.get("source_globs", [])
    files = glob_many(globs)
    print(f"[bold]Archivos .xpp detectados:[/bold] {len(files)}")

    if not files:
        print("[red]No se encontraron archivos. Revisá source_globs en config.yaml[/red]")
        return

    print("[bold]Parseando métodos X++...[/bold]")
    corpus = build_corpus(files)
    print(f"[bold]Métodos indexables:[/bold] {len(corpus)}")

    texts = [c["text"] for c in corpus]
    model_name = cfg.get("embedding_model", "BAAI/bge-small-en-v1.5")
    model = SentenceTransformer(model_name)

    print(f"[bold]Embeddings con:[/bold] {model_name}")
    embs = model.encode(texts, batch_size=64, show_progress_bar=True, normalize_embeddings=True)
    dim = embs.shape[1]

    print(f"[bold]Construyendo FAISS (dim={dim})...[/bold]")
    index = faiss.IndexFlatIP(dim)
    index.add(embs)

    faiss_path = os.path.join(index_dir, "faiss.index")
    meta_path = os.path.join(index_dir, "meta.jsonl")

    faiss.write_index(index, faiss_path)
    with open(meta_path, "w", encoding="utf-8") as f:
        for doc in corpus:
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")

    print(f"[green]OK[/green] Guardado:\n  - {faiss_path}\n  - {meta_path}")

if __name__ == "__main__":
    main()
