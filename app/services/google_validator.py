from __future__ import annotations

from dataclasses import dataclass
import httpx


@dataclass
class ValidationResult:
    corrected_address: str | None = None
    corrected_postal_code: str | None = None
    status: str = "nao_validado"
    source: str = "heuristica"
    warning: str = ""


async def validate_with_google(
    *,
    api_key: str,
    address: str,
    postal_code: str = "",
    country: str = "PT",
    timeout: float = 8.0,
) -> ValidationResult:
    """Optional Google Address Validation connector.

    If Google fails or is not configured, the route processor continues with internal rules.
    """
    if not api_key:
        return ValidationResult(warning="GOOGLE_MAPS_API_KEY não configurada")

    url = f"https://addressvalidation.googleapis.com/v1:validateAddress?key={api_key}"
    payload = {
        "address": {
            "regionCode": country,
            "addressLines": [address],
            "postalCode": postal_code or None,
        },
        "enableUspsCass": False,
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
    except Exception as exc:  # noqa: BLE001
        return ValidationResult(warning=f"Falha Google Address Validation: {exc}")

    result = data.get("result", {})
    address_data = result.get("address", {})
    verdict = result.get("verdict", {})

    formatted = address_data.get("formattedAddress")
    corrected_cp: str | None = None
    for component in address_data.get("addressComponents", []):
        if component.get("componentType") == "postal_code":
            corrected_cp = component.get("componentName", {}).get("text")
            break

    has_unconfirmed = bool(verdict.get("hasUnconfirmedComponents"))
    has_replaced = bool(verdict.get("hasReplacedComponents"))
    has_inferred = bool(verdict.get("hasInferredComponents"))

    if has_unconfirmed:
        status = "duvida"
    elif has_replaced or has_inferred:
        status = "corrigido"
    else:
        status = "validado"

    return ValidationResult(
        corrected_address=formatted,
        corrected_postal_code=corrected_cp,
        status=status,
        source="google_address_validation",
    )
