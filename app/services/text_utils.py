from __future__ import annotations

import re
from unidecode import unidecode

POSTAL_CODE_RE = re.compile(r"\b(\d{4})[-\s]?(\d{3})\b")
MULTISPACE_RE = re.compile(r"\s+")
PUNCT_RE = re.compile(r"[^\w\sºª\-/,.]")
LOWERCASE_WORDS = {"de", "da", "das", "do", "dos", "e"}

STREET_ABBREVIATIONS = [
    (re.compile(r"\bR\.?\s+", re.I), "Rua "),
    (re.compile(r"\bAv\.?\s+", re.I), "Avenida "),
    (re.compile(r"\bAven\.?\s+", re.I), "Avenida "),
    (re.compile(r"\bEstr\.?\s+", re.I), "Estrada "),
    (re.compile(r"\bTv\.?\s+", re.I), "Travessa "),
    (re.compile(r"\bTrav\.?\s+", re.I), "Travessa "),
    (re.compile(r"\bPct\.?\s+", re.I), "Praceta "),
    (re.compile(r"\bPcta\.?\s+", re.I), "Praceta "),
    (re.compile(r"\bLg\.?\s+", re.I), "Largo "),
]

COMMON_FIXES = {
    "vale de clma formoso": "Vale Formoso de Cima",
    "vale de cima formoso": "Vale Formoso de Cima",
    "vale formoso cima": "Vale Formoso de Cima",
    "infante d henrique": "Infante Dom Henrique",
    "infante dom henrique": "Infante Dom Henrique",
    "capitao leitao": "Capitão Leitão",
    "afonso annes penedo": "Afonso Annes Penedo",
    "georgina ribas": "Georgina Ribas",
    "fernando farinha": "Fernando Farinha",
    "fernando palha": "Fernando Palha",
    "fraternidade operaria": "Fraternidade Operária",
    "madalena iglesias": "Madalena Iglésias",
}

COMMERCIAL_KEYWORDS = {
    "lda", "unipessoal", "empresa", "loja", "armazem", "armazém", "comercial", "escritorio", "escritório",
    "clinica", "clínica", "hospital", "farmacia", "farmácia", "restaurante", "cafe", "café", "pastelaria",
    "hotel", "hostel", "mercado", "centro comercial", "shopping", "instituto", "universidade", "escola",
    "banco", "oficina", "stand", "atelier", "municipal", "servicos", "serviços", "ginásio", "ginasio",
    "sociedade", "associacao", "associação", "fundacao", "fundação", "supermercado", "continente", "pingo doce",
    "auchan", "lidl", "aldi", "minipreco", "minipreço", "el corte inglés", "el corte ingles", "ctt",
    "restaurante", "bar", "takeaway", "dentista", "advogado", "contabilidade", "consultorio", "consultório",
    "lavandaria", "cabeleireiro", "barbearia", "estetica", "estética", "academia", "crossfit", "cowork",
}


def collapse_spaces(value: str) -> str:
    return MULTISPACE_RE.sub(" ", value or "").strip()


def extract_postal_code(*values: object) -> str:
    for value in values:
        if value is None:
            continue
        match = POSTAL_CODE_RE.search(str(value))
        if match:
            return f"{match.group(1)}-{match.group(2)}"
    return ""


def remove_postal_code(text: str) -> str:
    return collapse_spaces(POSTAL_CODE_RE.sub("", text or ""))


def title_pt(text: str) -> str:
    words = collapse_spaces(text).split(" ")
    formatted: list[str] = []
    for i, word in enumerate(words):
        clean = word.strip()
        if not clean:
            continue
        clean_ascii = unidecode(clean.lower())
        if i > 0 and clean_ascii in LOWERCASE_WORDS:
            formatted.append(clean.lower())
        elif re.fullmatch(r"\d+[A-Za-z]?", clean):
            formatted.append(clean.upper())
        else:
            formatted.append(clean[:1].upper() + clean[1:].lower())
    return " ".join(formatted)


def apply_common_fixes(text: str) -> tuple[str, bool, list[str]]:
    updated = text
    applied: list[str] = []
    lower_ascii = unidecode(updated.lower())
    for wrong, right in COMMON_FIXES.items():
        wrong_ascii = unidecode(wrong.lower())
        if wrong_ascii in lower_ascii:
            # Flexible regex ignoring repeated spaces. This covers most typos already observed in real lists.
            flexible = re.compile(r"\b" + r"\s+".join(map(re.escape, wrong.split())) + r"\b", re.I)
            new_updated = flexible.sub(right, updated)
            updated = new_updated if new_updated != updated else updated
            applied.append(f"{wrong} → {right}")
            lower_ascii = unidecode(updated.lower())
    return updated, bool(applied), applied


def normalize_address_text(address: str) -> tuple[str, bool, list[str]]:
    original = str(address or "")
    text = collapse_spaces(original)
    text = PUNCT_RE.sub(" ", text)
    text = collapse_spaces(text.replace(",", " "))

    changed = text != original
    notes: list[str] = []

    for pattern, replacement in STREET_ABBREVIATIONS:
        new_text = pattern.sub(replacement, text)
        if new_text != text:
            changed = True
            text = new_text

    text_without_cp = remove_postal_code(text)
    if text_without_cp != text:
        changed = True
        text = text_without_cp

    text, fixed, applied = apply_common_fixes(text)
    if fixed:
        changed = True
        notes.extend(applied)

    text = title_pt(text)
    text = text.replace(" Nº ", " ").replace(" N. ", " ").replace(" N° ", " ")
    text = collapse_spaces(text)
    return text, changed, notes


def normalized_key(postal_code: str, address: str) -> str:
    text = f"{postal_code} {address}".lower()
    text = unidecode(text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return collapse_spaces(text)


def classify_address_type(row_text: str, address: str) -> str:
    haystack = unidecode(f"{row_text} {address}".lower())
    for keyword in COMMERCIAL_KEYWORDS:
        if unidecode(keyword.lower()) in haystack:
            return "comercial"
    return "residência"
