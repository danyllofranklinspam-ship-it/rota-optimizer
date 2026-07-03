from typing import Any, Literal
from pydantic import BaseModel, Field

AddressType = Literal["residência", "comercial", "indefinido"]
ValidationStatus = Literal["validado", "corrigido", "duvida", "nao_validado"]


class DeliveryItem(BaseModel):
    linha_original: int
    codigo_postal: str = ""
    endereco: str = ""
    tipo: AddressType = "indefinido"
    observacao: str = ""
    status_validacao: ValidationStatus = "nao_validado"
    fonte_validacao: str = "heuristica"
    endereco_original: str = ""
    codigo_postal_original: str = ""
    dados_originais: dict[str, Any] = Field(default_factory=dict)


class RouteProcessSummary(BaseModel):
    job_id: str
    total_entregas: int
    enderecos_corrigidos: int
    enderecos_repetidos: int
    enderecos_com_duvida: int
    comerciais: int
    residencias: int
    indefinidos: int
    download_xlsx: str
    download_json: str


class RouteProcessResponse(BaseModel):
    resumo: RouteProcessSummary
    resultado: list[DeliveryItem]
