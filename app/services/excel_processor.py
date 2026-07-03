from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.models.schemas import DeliveryItem, RouteProcessResponse, RouteProcessSummary
from app.services.google_validator import validate_with_google
from app.services.text_utils import (
    classify_address_type,
    collapse_spaces,
    extract_postal_code,
    normalize_address_text,
    normalized_key,
)
from app.settings import settings

POSTAL_COL_HINTS = ["cep", "cp", "codigo postal", "código postal", "postal", "zip"]
ADDRESS_COL_HINTS = ["morada", "endereco", "endereço", "address", "rua", "street", "destino", "morada completa"]
NAME_COL_HINTS = ["nome", "cliente", "destinatário", "destinatario", "empresa", "contacto", "contato"]


class RouteProcessorError(Exception):
    pass


def _norm_col(name: object) -> str:
    return str(name or "").strip().lower()


def _find_column(columns: list[str], hints: list[str]) -> str | None:
    normalized = {_norm_col(c): c for c in columns}
    for hint in hints:
        for norm, original in normalized.items():
            if hint in norm:
                return original
    return None


def _row_as_text(row: pd.Series) -> str:
    values = [str(v) for v in row.to_dict().values() if pd.notna(v) and str(v).strip()]
    return collapse_spaces(" | ".join(values))


def _read_best_sheet(file_path: Path) -> pd.DataFrame:
    try:
        if file_path.suffix.lower() == ".csv":
            return pd.read_csv(file_path, dtype=str).fillna("")
        sheets = pd.read_excel(file_path, sheet_name=None, dtype=str)
    except Exception as exc:  # noqa: BLE001
        raise RouteProcessorError(f"Não foi possível ler o ficheiro: {exc}") from exc

    if not sheets:
        raise RouteProcessorError("O ficheiro não tem folhas legíveis.")

    scored: list[tuple[int, str, pd.DataFrame]] = []
    for sheet_name, df in sheets.items():
        if df.empty:
            continue
        df = df.fillna("")
        columns = list(df.columns)
        score = 0
        if _find_column(columns, POSTAL_COL_HINTS):
            score += 3
        if _find_column(columns, ADDRESS_COL_HINTS):
            score += 3
        sample_text = " ".join(_row_as_text(row) for _, row in df.head(25).iterrows())
        if extract_postal_code(sample_text):
            score += 2
        score += min(len(df), 100) // 20
        scored.append((score, sheet_name, df))

    if not scored:
        raise RouteProcessorError("Nenhuma folha contém dados para processar.")

    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[0][2].fillna("")


def _extract_address_and_postal(row: pd.Series, postal_col: str | None, address_col: str | None) -> tuple[str, str]:
    row_text = _row_as_text(row)
    postal_original = str(row.get(postal_col, "")) if postal_col else ""
    address_original = str(row.get(address_col, "")) if address_col else ""

    postal_code = extract_postal_code(postal_original, address_original, row_text)

    if address_original.strip():
        address = address_original
    else:
        address = row_text

    return collapse_spaces(address), postal_code


async def process_excel(
    *,
    file_path: Path,
    country: str = "PT",
    use_google: bool = False,
) -> RouteProcessResponse:
    df = _read_best_sheet(file_path)
    columns = list(df.columns)
    postal_col = _find_column(columns, POSTAL_COL_HINTS)
    address_col = _find_column(columns, ADDRESS_COL_HINTS)

    items: list[DeliveryItem] = []
    corrected_count = 0
    doubt_count = 0

    for idx, row in df.iterrows():
        if not _row_as_text(row):
            continue
        raw_address, raw_postal = _extract_address_and_postal(row, postal_col, address_col)
        clean_address, changed, notes = normalize_address_text(raw_address)
        clean_postal = extract_postal_code(raw_postal, raw_address, _row_as_text(row))
        row_text = _row_as_text(row)

        status = "corrigido" if changed else "nao_validado"
        source = "heuristica"
        observations: list[str] = []
        if notes:
            observations.append("Correção aplicada: " + "; ".join(notes))

        if use_google and settings.enable_google_validation and settings.google_maps_api_key:
            validation = await validate_with_google(
                api_key=settings.google_maps_api_key,
                address=clean_address,
                postal_code=clean_postal,
                country=country,
            )
            source = validation.source
            status = validation.status
            if validation.corrected_address:
                clean_address = normalize_address_text(validation.corrected_address)[0]
            if validation.corrected_postal_code:
                clean_postal = extract_postal_code(validation.corrected_postal_code) or clean_postal
            if validation.warning:
                observations.append(validation.warning)
        elif use_google and not settings.google_maps_api_key:
            observations.append("Google solicitado, mas GOOGLE_MAPS_API_KEY não está configurada.")

        if not clean_postal:
            status = "duvida"
            observations.append("Código postal não identificado; verificar manualmente.")
        if not clean_address:
            status = "duvida"
            observations.append("Morada não identificada; verificar manualmente.")

        if status == "corrigido":
            corrected_count += 1
        if status == "duvida":
            doubt_count += 1

        tipo = classify_address_type(row_text, clean_address)

        items.append(
            DeliveryItem(
                linha_original=int(idx) + 2,
                codigo_postal=clean_postal,
                endereco=clean_address,
                tipo=tipo,
                observacao=" | ".join(dict.fromkeys(observations)),
                status_validacao=status,
                fonte_validacao=source,
                endereco_original=raw_address,
                codigo_postal_original=raw_postal,
                dados_originais={str(k): ("" if pd.isna(v) else str(v)) for k, v in row.to_dict().items()},
            )
        )

    if not items:
        raise RouteProcessorError("Não encontrei linhas válidas para processar.")

    repeated_groups = _mark_duplicates(items)

    job_id = uuid4().hex[:12]
    job_dir = settings.data_dir / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    xlsx_path = job_dir / "rotas_corrigidas.xlsx"
    json_path = job_dir / "rotas_corrigidas.json"
    _export_xlsx(items, xlsx_path, repeated_groups)

    summary = RouteProcessSummary(
        job_id=job_id,
        total_entregas=len(items),
        enderecos_corrigidos=corrected_count,
        enderecos_repetidos=len(repeated_groups),
        enderecos_com_duvida=doubt_count,
        comerciais=sum(1 for item in items if item.tipo == "comercial"),
        residencias=sum(1 for item in items if item.tipo == "residência"),
        indefinidos=sum(1 for item in items if item.tipo == "indefinido"),
        download_xlsx=f"/api/rotas/{job_id}/download/xlsx",
        download_json=f"/api/rotas/{job_id}/download/json",
    )

    response = RouteProcessResponse(resumo=summary, resultado=items)
    json_path.write_text(response.model_dump_json(indent=2), encoding="utf-8")
    return response


def _mark_duplicates(items: list[DeliveryItem]) -> dict[str, list[DeliveryItem]]:
    groups: dict[str, list[DeliveryItem]] = {}
    for item in items:
        key = normalized_key(item.codigo_postal, item.endereco)
        if key:
            groups.setdefault(key, []).append(item)

    repeated = {key: group for key, group in groups.items() if len(group) > 1}
    for group in repeated.values():
        note = f"Observação: {len(group)} entregas para este mesmo endereço."
        for item in group:
            if item.observacao:
                item.observacao = f"{item.observacao} | {note}"
            else:
                item.observacao = note
    return repeated


def _format_final_line(item: DeliveryItem) -> str:
    base = f"{item.codigo_postal}, {item.endereco}, {item.tipo}"
    if item.observacao:
        return f"{base} — {item.observacao}"
    return base


def _export_xlsx(items: list[DeliveryItem], path: Path, repeated_groups: dict[str, list[DeliveryItem]]) -> None:
    rows: list[dict[str, Any]] = []
    for item in items:
        rows.append(
            {
                "Lista final": _format_final_line(item),
                "Código postal": item.codigo_postal,
                "Endereço corrigido": item.endereco,
                "Tipo": item.tipo,
                "Observação": item.observacao,
                "Status validação": item.status_validacao,
                "Fonte": item.fonte_validacao,
                "Linha original": item.linha_original,
                "Endereço original": item.endereco_original,
                "Código postal original": item.codigo_postal_original,
            }
        )

    summary_rows = [
        {"Indicador": "Total de entregas", "Valor": len(items)},
        {"Indicador": "Endereços repetidos", "Valor": len(repeated_groups)},
        {"Indicador": "Comerciais", "Valor": sum(1 for i in items if i.tipo == "comercial")},
        {"Indicador": "Residências", "Valor": sum(1 for i in items if i.tipo == "residência")},
        {"Indicador": "Indefinidos", "Valor": sum(1 for i in items if i.tipo == "indefinido")},
        {"Indicador": "Com dúvida", "Valor": sum(1 for i in items if i.status_validacao == "duvida")},
    ]
    duplicate_rows = []
    for group in repeated_groups.values():
        first = group[0]
        duplicate_rows.append(
            {
                "Código postal": first.codigo_postal,
                "Endereço": first.endereco,
                "Quantidade": len(group),
                "Linhas originais": ", ".join(str(item.linha_original) for item in group),
            }
        )

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame(rows)[["Lista final"]].to_excel(writer, index=False, sheet_name="Só Lista")
        pd.DataFrame(rows).to_excel(writer, index=False, sheet_name="Lista Corrigida")
        pd.DataFrame(duplicate_rows).to_excel(writer, index=False, sheet_name="Repetidos")
        pd.DataFrame(summary_rows).to_excel(writer, index=False, sheet_name="Resumo")

        workbook = writer.book
        header_fill = PatternFill("solid", fgColor="172033")
        header_font = Font(color="FFFFFF", bold=True)
        thin = Side(style="thin", color="D5DAE3")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        for worksheet in workbook.worksheets:
            worksheet.freeze_panes = "A2"
            for cell in worksheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = border
            for row in worksheet.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment = Alignment(vertical="top", wrap_text=True)
                    cell.border = border
            for col_idx, col_cells in enumerate(worksheet.columns, start=1):
                max_len = max(len(str(cell.value or "")) for cell in col_cells[:100])
                worksheet.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 2, 12), 80)
            worksheet.auto_filter.ref = worksheet.dimensions


def get_job_file(job_id: str, extension: str) -> Path:
    if extension not in {"xlsx", "json"}:
        raise RouteProcessorError("Formato inválido. Use xlsx ou json.")
    path = settings.data_dir / job_id / f"rotas_corrigidas.{extension}"
    if not path.exists():
        raise RouteProcessorError("Job não encontrado ou ficheiro expirado.")
    return path
