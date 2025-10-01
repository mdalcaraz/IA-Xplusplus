# RAG X++ PoC — Local, rápido y minimalista

Este MVP indexa código X++ (archivos `.xpp`) por **método** y permite consultarlo con búsqueda semántica (FAISS) + opcional BM25.
Luego podés **inyectar el contexto** al LLM local (Ollama o llama.cpp).

## Requisitos
- Python 3.10+
- Windows o Linux (probado localmente en ambos)
- (Opcional) **Ollama** con un modelo de código liviano (por ej. `qwen2.5-coder:7b` o `deepseek-coder-v2:light` cuantizados)
- o **llama.cpp** (vía `llama-cpp-python`) con un `.gguf` en tu disco.

## Instalación rápida (Windows PowerShell)
```ps1
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Instalación rápida (Linux/macOS)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuración
Editá `config.yaml`:
- `source_globs`: rutas a tus paquetes de D365FO (por ej. `K:/AosService/PackagesLocalDirectory/*/AxClass/*.xpp` en on‑prem/DevBox).
- `embedding_model`: modelo de embeddings (por defecto `BAAI/bge-small-en-v1.5` – rápido y suficiente p/MVP).
- `use_bm25`: activar BM25 clásico como señal adicional.
- `llm.backend`: `ollama` o `llama_cpp` (opcional).
- `llm.model`: nombre del modelo en Ollama o ruta al `.gguf`.

## Indexación
```bash
python -m src.indexer
```
Crea `index/faiss.index` y `index/meta.jsonl`.

## Consulta (solo recuperación)
```bash
python -m src.retriever "¿Cómo obtener phoneticName en el formulario CustTable?"
```

## Consulta con LLM (Ollama o llama.cpp)
```bash
python -m src.ask_cli "¿Cómo obtener phoneticName en el formulario CustTable?"
```

> El prompt del sistema está en `prompt/system_prompt.txt`. Ajustalo a tu estilo (español/empresa, formato de citas, etc.).

## Estructura
```
xpp_rag_poc/
  config.yaml
  requirements.txt
  prompt/system_prompt.txt
  src/
    parser_xpp.py
    indexer.py
    retriever.py
    ask_cli.py
    utils.py
  data/              # (opcional) datasets o mappings requisito→código
  index/             # (se crea al indexar)
  tests/smoke_queries.txt
```

## Próximos pasos sugeridos
1) **Apuntar** `source_globs` a tus paquetes X++ y correr `indexer`.
2) Probar preguntas típicas (ver `tests/smoke_queries.txt`).
3) Si estás conforme con la recuperación, **activar LLM** en `config.yaml` y usar `ask_cli` para respuestas completas.
4) Iterar el **parser** para cubrir más artefactos (tables, enums, forms, event handlers).

---

### Notas sobre rutas D365FO
En DevBox/OneBox local, el código suele estar bajo `PackagesLocalDirectory`:
- `.../AxClass/*.xpp` (clases X++)
- (Opcional) Podés agregar más globs para AxTable/AxForm si mantenés `.xpp` con métodos de formularios o código de tablas.


## Revisar Integridad
Desde el repositorio
```
.\.venv\Scripts\Activate.ps1
```

```
python -c "import sys; print(sys.executable)"             # debe apuntar a F:\IA\xpp_rag_poc\.venv\Scripts\python.exe
```

```
ollama --version                                         # debe responder 0.12.2 (o similar)
```

```
ollama list                                              # debe mostrar qwen2.5-coder:7b
```

```
echo hola | ollama run qwen2.5-coder:7b
```