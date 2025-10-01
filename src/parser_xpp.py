import re
from typing import List, Dict, Iterator
from .utils import Artifact

CLASS_RE = re.compile(r'^\s*(?:final\s+)?class\s+([A-Za-z_][A-Za-z0-9_]*)', re.IGNORECASE)
# Aprox. de firmas X++ (métodos). Maneja atributos previos [Attr(...)] y modificadores.
METHOD_RE = re.compile(
    r'^(?P<prefix>\s*(?:\[[^\]]+\]\s*)*)'                       # atributos opcionales
    r'(?P<mod>(?:public|private|protected|internal)\s+)?'       # modificador visibilidad
    r'(?P<static>static\s+)?'
    r'(?:(?:server|client)\s+)?'
    r'(?P<final>final\s+)?'
    r'(?P<ret>[A-Za-z_][A-Za-z0-9_<>]*)\s+'                     # tipo retorno
    r'(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*'                      # nombre método
    r'\((?P<args>[^)]*)\)\s*'                                   # argumentos
    r'(\{|$)',                                                  # apertura de bloque o fin (si está en línea siguiente)
    re.IGNORECASE
)

def _strip_block_comments(s: str) -> str:
    # Quita /* ... */ para simplificar búsqueda de llaves
    return re.sub(r'/\*.*?\*/', '', s, flags=re.DOTALL)

def parse_xpp_file(filepath: str) -> List[Artifact]:
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()

    text_no_block = _strip_block_comments(text)
    lines = text_no_block.splitlines()
    artifacts: List[Artifact] = []

    class_name = None
    for i, line in enumerate(lines):
        mclass = CLASS_RE.match(line)
        if mclass:
            class_name = mclass.group(1)

        mm = METHOD_RE.match(line)
        if not mm:
            continue

        method_name = mm.group('name')
        signature = line.strip()
        modifiers = []
        if mm.group('mod'): modifiers.append(mm.group('mod').strip())
        if mm.group('static'): modifiers.append('static')
        if mm.group('final'): modifiers.append('final')

        # Encontrar el bloque del método por balanceo de llaves
        start_idx = i
        # Método puede abrir bloque en la misma línea o en la siguiente
        brace_open_here = '{' in line
        brace_count = 0
        found_block = False
        j = i
        max_j = len(lines) - 1

        while j <= max_j:
            l = lines[j]
            # ignorar llaves en comentarios de línea
            l_nocom = re.sub(r'//.*$', '', l)

            brace_count += l_nocom.count('{')
            brace_count -= l_nocom.count('}')
            if brace_open_here and brace_count == 0:
                # método de una sola línea (raro) o bloque vacío
                end_idx = j
                found_block = True
                break
            if not brace_open_here and '{' in l_nocom:
                brace_open_here = True
                # ya contamos arriba, seguimos
            if brace_open_here and brace_count == 0:
                end_idx = j
                found_block = True
                break
            j += 1

        if not found_block:
            # Sin bloque claro; tomar hasta la próxima firma o fin de archivo
            k = i + 1
            while k <= max_j and not METHOD_RE.match(lines[k]):
                k += 1
            end_idx = k - 1

        # Extraer código y docstring (comentarios justo encima con /// o //)
        # Buscar comentarios en las líneas previas inmediatas
        doc_lines = []
        di = i - 1
        while di >= 0 and (lines[di].strip().startswith('///') or lines[di].strip().startswith('//')):
            doc_lines.append(lines[di].strip().lstrip('/ ').rstrip())
            di -= 1
        docstring = '\n'.join(reversed(doc_lines))

        code_block = '\n'.join(lines[start_idx:end_idx+1])
        art = Artifact(
            id=f"{filepath}:{start_idx+1}-{end_idx+1}",
            type="class_method",
            class_name=class_name or "UnknownClass",
            method_name=method_name,
            signature=signature,
            modifiers=modifiers,
            code=code_block,
            docstring=docstring,
            filepath=filepath,
            start_line=start_idx+1,
            end_line=end_idx+1
        )
        artifacts.append(art)

    return artifacts
