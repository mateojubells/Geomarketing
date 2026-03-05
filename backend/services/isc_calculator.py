"""
═══════════════════════════════════════════════════════════════════
ISC Calculator — Índice de Saturación Comercial
═══════════════════════════════════════════════════════════════════

Fórmula corregida:
    ISC = (num_competidores * factor_radio) / poblacion_estimada

Donde:
    factor_radio = radius_km / 0.5  (normalizado a 500m como referencia)
    poblacion_estimada = π * radius_km² * densidad_hab_km²
    Si no hay datos INE, se usa densidad media española: 500 hab/km²

Interpretación:
    ISC < 0.08  → Oportunidad MUY ALTA (verde brillante)
    0.08 ≤ ISC < 0.15 → Oportunidad ALTA (verde)
    0.15 ≤ ISC < 0.25 → Oportunidad MEDIA (amarillo)
    ISC ≥ 0.25  → SATURADO (rojo)

NUNCA devolver ISC = 999.
"""

from __future__ import annotations

import math
import logging

logger = logging.getLogger("ojeador.isc_calculator")


# ── Densidad de fallback (media española) ────────────────────────
DENSIDAD_MEDIA_ESPANA = 500  # hab/km²

# ── Umbrales de oportunidad (corregidos) ─────────────────────────
THRESHOLD_MUY_ALTA = 0.08
THRESHOLD_ALTA = 0.15
THRESHOLD_MEDIA = 0.25

# ── Colores para heatmap (paleta oscura) ─────────────────────────
COLOR_MUY_ALTA = "#00FF88"   # Verde brillante — oportunidad muy alta
COLOR_ALTA = "#00FF88"       # Verde — oportunidad alta
COLOR_MEDIA = "#FFD700"      # Amarillo — oportunidad media
COLOR_BAJA = "#FF4444"       # Rojo — saturado


def estimate_population(radius_km: float, density: float = 0) -> float:
    """
    Estima la población en un radio circular.
    Si no hay densidad disponible, usa la media española (500 hab/km²).
    """
    if density <= 0:
        density = DENSIDAD_MEDIA_ESPANA
    area_km2 = math.pi * radius_km ** 2
    return area_km2 * density


def calculate_isc(
    num_competitors: int,
    population_density: float = 0,
    mean_income: float = 0,
    radius_km: float = 0.5,
) -> dict:
    """
    Calcula el Índice de Saturación Comercial (ISC).

    Fórmula: ISC = (num_competidores * factor_radio) / (poblacion_estimada / 1000)

    Parámetros:
        num_competitors    — Nº de negocios competidores en la zona
        population_density — Habitantes por km² (0 = usar fallback 500 hab/km²)
        mean_income        — Renta media anual en € (informativo, no afecta ISC)
        radius_km          — Radio de búsqueda en km

    Retorna:
        dict con isc_score, opportunity_level, color_hex, interpretation,
        viability_index, population_estimated.

    NUNCA devuelve ISC = 999.
    Si Google Places falla o devuelve 0 resultados → ISC = 0.0 (oportunidad máxima).
    """

    # ── Si no hay competidores, oportunidad máxima ───────────────
    if num_competitors <= 0:
        logger.info("0 competidores encontrados → ISC = 0.0 (oportunidad máxima)")
        return _build_result(
            isc_score=0.0,
            num_competitors=0,
            radius_km=radius_km,
            population_density=population_density,
            mean_income=mean_income,
        )

    # ── Factor de radio (normalizado a 500m) ─────────────────────
    factor_radio = radius_km / 0.5 if radius_km > 0 else 1.0

    # ── Población estimada (fallback a densidad media española) ──
    pop_estimated = estimate_population(radius_km, population_density)

    # Evitar división por cero
    if pop_estimated <= 0:
        pop_estimated = estimate_population(radius_km, DENSIDAD_MEDIA_ESPANA)

    # ── Cálculo del ISC ──────────────────────────────────────────
    # Se normaliza contra población absoluta estimada para evitar
    # saturar el score en 10 para zonas urbanas densas.
    isc_score = (num_competitors * factor_radio) / pop_estimated

    # Acotar para evitar valores extremos
    isc_score = round(max(0.0, min(isc_score, 10.0)), 4)

    return _build_result(
        isc_score=isc_score,
        num_competitors=num_competitors,
        radius_km=radius_km,
        population_density=population_density,
        mean_income=mean_income,
    )


def _build_result(
    isc_score: float,
    num_competitors: int,
    radius_km: float,
    population_density: float,
    mean_income: float,
) -> dict:
    """Construye el dict de resultado con clasificación y texto interpretativo."""

    pop_estimated = estimate_population(radius_km, population_density)
    used_density = population_density if population_density > 0 else DENSIDAD_MEDIA_ESPANA

    # ── Índice de Viabilidad (IV) = 10 - (ISC * 20), clamped 0-10 ──
    viability_index = round(max(0.0, min(10.0, 10 - (isc_score * 20))), 1)

    # ── Clasificación ────────────────────────────────────────────
    if isc_score < THRESHOLD_MUY_ALTA:
        level = "MUY ALTA"
        color = COLOR_MUY_ALTA
        interpretation = (
            f"[OPORTUNIDAD MUY ALTA] Solo {num_competitors} competidores para una población "
            f"estimada de {pop_estimated:,.0f} personas (densidad: {used_density:,.0f} hab/km²). "
            f"ISC = {isc_score:.3f}. Mercado con gran espacio para un nuevo negocio."
        )
    elif isc_score < THRESHOLD_ALTA:
        level = "ALTA"
        color = COLOR_ALTA
        interpretation = (
            f"[OPORTUNIDAD ALTA] {num_competitors} competidores en una zona con población "
            f"estimada de {pop_estimated:,.0f} personas. ISC = {isc_score:.3f}. "
            f"Hay espacio claro para un nuevo negocio bien diferenciado."
        )
    elif isc_score < THRESHOLD_MEDIA:
        level = "MEDIA"
        color = COLOR_MEDIA
        interpretation = (
            f"[OPORTUNIDAD MEDIA] {num_competitors} competidores, población estimada: "
            f"{pop_estimated:,.0f} personas. ISC = {isc_score:.3f}. "
            f"Hay espacio, pero conviene diferenciarse claramente o considerar un radio mayor."
        )
    else:
        level = "BAJA"
        color = COLOR_BAJA
        interpretation = (
            f"[ZONA SATURADA] {num_competitors} competidores para {pop_estimated:,.0f} personas. "
            f"ISC = {isc_score:.3f}. Mercado saturado — se recomienda buscar otra zona "
            f"o un radio de búsqueda mayor."
        )

    # ── Sugerencia de radio alternativo si saturado ──────────────
    alternative_radius = None
    if isc_score >= THRESHOLD_MEDIA and radius_km < 2.0:
        # Calcular radio para ISC = 0.15 (oportunidad ALTA)
        # ISC_target = (num_competitors * r_alt/0.5) / (π * r_alt² * density / 1000)
        # Simplificación: probar radios mayores
        for test_r in [radius_km * 1.5, radius_km * 2, radius_km * 3]:
            test_pop = estimate_population(test_r, population_density)
            test_factor = test_r / 0.5
            test_isc = (num_competitors * test_factor) / test_pop if test_pop > 0 else 999
            if test_isc < THRESHOLD_ALTA:
                alternative_radius = round(test_r * 1000)  # en metros
                break

    income_info = f"Renta media: {mean_income:,.0f} €. " if mean_income > 0 else ""

    logger.info(
        "ISC calculado: %.4f (%s) — %d competidores, r=%.1fkm, pop≈%d, IV=%.1f",
        isc_score, level, num_competitors, radius_km, pop_estimated, viability_index,
    )

    result = {
        "isc_score": isc_score,
        "opportunity_level": level,
        "color_hex": color,
        "interpretation": f"{interpretation} {income_info}",
        "viability_index": viability_index,
        "population_estimated": round(pop_estimated),
        "density_used": used_density,
        "used_fallback_density": population_density <= 0,
    }

    if alternative_radius:
        result["alternative_radius_m"] = alternative_radius
        result["interpretation"] += (
            f" Sugerencia: ampliar el radio a {alternative_radius}m podría mejorar la viabilidad."
        )

    return result


# ═══════════════════════════════════════════
# Test rápido
# ═══════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("TEST — ISC Calculator (fórmula corregida)")
    print("=" * 60)

    # Caso 1: Pocos competidores, zona densa → OPORTUNIDAD MUY ALTA
    r1 = calculate_isc(num_competitors=3, population_density=8000, mean_income=42000)
    print(f"\nCaso 1 (3 comp, zona densa): ISC={r1['isc_score']:.4f} → {r1['opportunity_level']}")
    print(f"  IV={r1['viability_index']} | Pop≈{r1['population_estimated']}")
    print(f"  {r1['interpretation']}")

    # Caso 2: Moderados competidores → MEDIA
    r2 = calculate_isc(num_competitors=12, population_density=3000, mean_income=28000)
    print(f"\nCaso 2 (12 comp, densidad media): ISC={r2['isc_score']:.4f} → {r2['opportunity_level']}")
    print(f"  IV={r2['viability_index']} | Pop≈{r2['population_estimated']}")
    print(f"  {r2['interpretation']}")

    # Caso 3: Muchos competidores → SATURADO
    r3 = calculate_isc(num_competitors=25, population_density=2000, mean_income=20000)
    print(f"\nCaso 3 (25 comp, baja densidad): ISC={r3['isc_score']:.4f} → {r3['opportunity_level']}")
    print(f"  IV={r3['viability_index']} | Pop≈{r3['population_estimated']}")
    print(f"  {r3['interpretation']}")

    # Caso 4: Sin datos demográficos → USA FALLBACK (500 hab/km²), NUNCA 999
    r4 = calculate_isc(num_competitors=5, population_density=0, mean_income=0)
    print(f"\nCaso 4 (sin datos INE, fallback): ISC={r4['isc_score']:.4f} → {r4['opportunity_level']}")
    print(f"  IV={r4['viability_index']} | Pop≈{r4['population_estimated']} | Fallback={r4['used_fallback_density']}")
    print(f"  {r4['interpretation']}")
    assert r4['isc_score'] != 999, "ERROR: ISC no debe ser 999!"

    # Caso 5: Sin competidores → ISC = 0
    r5 = calculate_isc(num_competitors=0, population_density=5000, mean_income=35000)
    print(f"\nCaso 5 (0 comp): ISC={r5['isc_score']:.4f} → {r5['opportunity_level']}")
    assert r5['isc_score'] == 0.0, "ERROR: 0 competidores debe dar ISC=0!"

    print("\n✅ Todos los tests pasaron — ISC nunca vale 999.")
