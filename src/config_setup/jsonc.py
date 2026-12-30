"""Edição localizada de configurações JSONC sem reformatar o arquivo."""

import json
import re

# Ignorar comentários e vírgulas finais mantendo as posições dos caracteres.
_TRAILING = re.compile(r'"(?:[^"\\]|\\.)*"|,(?=\s*[}\]])', re.S)
_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|//[^\r\n]*|/\*.*?\*/', re.S)


def _mask(match):
    value = match.group()
    return value if value.startswith('"') else " " * len(value)


def _trailing(match):
    if match.group() == "," and match.string[:match.start()].rstrip().endswith(("[", "{")):
        raise ValueError("Vírgula inesperada em JSONC")
    return _mask(match)


def _invalid_constant(value):
    raise ValueError("Número inválido em JSONC")


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Chave JSONC repetida")
    return result


class Document:
    def __init__(self, data: bytes):
        self.text = data.decode("utf-8")
        self.clean = _TRAILING.sub(_trailing, _TOKEN.sub(_mask, self.text))
        if self.text.startswith("\ufeff"):
            self.clean = " " + self.clean[1:]
        self.root = json.loads(
            self.clean, object_pairs_hook=_unique, parse_constant=_invalid_constant
        )
        if not isinstance(self.root, dict):
            raise ValueError("Objeto JSONC esperado")
        self.decoder = json.JSONDecoder()
        self.spans = {}
        self.edits = []
        self._index(self.root, (), 0)

    def _index(self, value, path, start):
        start = re.compile(r"\s*").match(self.clean, start).end()
        if isinstance(value, (dict, list)):
            end = start + 1
            items = value.items() if isinstance(value, dict) else enumerate(value)
            for index, (key, item) in enumerate(items):
                if index:
                    end = self.clean.index(",", end) + 1
                if isinstance(value, dict):
                    _, end = self.decoder.raw_decode(self.clean, self.clean.index('"', end))
                    end = self.clean.index(":", end) + 1
                end = self._index(item, (*path, key), end)
            end = self.clean.index("}" if isinstance(value, dict) else "]", end) + 1
        else:
            _, end = self.decoder.raw_decode(self.clean, start)
        self.spans[path] = start, end
        return end

    def insert(self, path, body, populated):
        start = self.spans[path][0] + 1
        self.edits.append((start, start, body + (", " if populated else "")))

    def update(self, path, obj, values):
        additions = {}
        for key, value in values.items():
            if key not in obj:
                additions[key] = value
            elif isinstance(value, dict):
                if not isinstance(obj[key], dict):
                    raise ValueError(f"Objeto esperado em {key}")
                self.update((*path, key), obj[key], value)
            elif obj[key] != value or type(obj[key]) is not type(value):
                start, end = self.spans[(*path, key)]
                self.edits.append((start, end, json.dumps(value, ensure_ascii=False)))
        if additions:
            self.insert(path, json.dumps(additions, ensure_ascii=False)[1:-1], bool(obj))

    def render(self):
        text = self.text
        for start, end, body in sorted(self.edits, reverse=True):
            text = text[:start] + body + text[end:]
        return text.encode("utf-8")


def update_jsonc(data: bytes, values: dict) -> bytes:
    doc = Document(data)
    doc.update((), doc.root, values)
    return doc.render()
