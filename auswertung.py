"""Auswertungslogik für die Streamlit-Präsentation (E-Auto vs. Verbrenner).

Gleiche Rechnung wie paare.py:
    Gesamtkosten über 5 Jahre = ct/km * km pro Jahr * 5 / 100
    Differenz = E-Auto - Verbrenner   (negativ = E-Auto günstiger)

Neu gegenüber paare.py: der Strompreis. Der ADAC veröffentlicht die Kosten der E-Autos
für 35, 45 und 60 ct/kWh. Dazwischen wird linear interpoliert, weil die Energiekosten
linear mit dem Strompreis steigen. Die Kosten der Verbrenner ändern sich nicht.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from paare_liste import PAARE

DATEN = Path(__file__).parent / "daten"
KM = [10000, 15000, 20000, 30000]
JAHRE = 5
STROMPREISE = [35, 45, 60]
SEGMENTE = list(dict.fromkeys(segment for segment, _, _ in PAARE))
SPALTE = {km: f"Kosten_{km}km_ct_pro_km" for km in KM}
PAAR_SPALTEN = ["Segment", "Verbrenner", "E_Auto", "Antrieb_V", "Preis_V", "Preis_E"]


# ----------------------------------------------------------------------------- Daten
def lade_fahrzeuge():
    """Liest die drei ADAC-Tabellen (35 / 45 / 60 ct/kWh) ein, Index = Fahrzeugname."""
    fahrzeuge = {}
    for preis in STROMPREISE:
        df = pd.read_csv(DATEN / f"fahrzeuge_{preis}ct.csv")
        # wie in paare.py: bei doppelten Namen (MINI Cooper One) die erste Zeile behalten
        fahrzeuge[preis] = df.drop_duplicates(subset=["Fahrzeug"], keep="first").set_index("Fahrzeug")
    return fahrzeuge


def lade_bev_je_ladepunkt():
    """BEV je öffentlichem Ladepunkt für die 9 Regionen und NRW gesamt."""
    return pd.read_csv(DATEN / "bev_je_ladepunkt_nrw.csv")


def paare_basis(fahrzeuge):
    """Pro Paar die ct/km-Werte: Verbrenner (immer 35 ct) und E-Auto bei 35 / 45 / 60 ct/kWh."""
    zeilen = []
    for segment, verbrenner, e_auto in PAARE:
        zeile = {
            "Segment": segment,
            "Verbrenner": verbrenner,
            "E_Auto": e_auto,
            "Antrieb_V": fahrzeuge[35].loc[verbrenner, "Antrieb_Code"],
            "Preis_V": fahrzeuge[35].loc[verbrenner, "Grundpreis_EUR"],
            "Preis_E": fahrzeuge[35].loc[e_auto, "Grundpreis_EUR"],
        }
        for km in KM:
            zeile[f"Vct_{km}"] = fahrzeuge[35].loc[verbrenner, SPALTE[km]]
            for preis in STROMPREISE:
                zeile[f"Ect_{km}_{preis}"] = fahrzeuge[preis].loc[e_auto, SPALTE[km]]
        zeilen.append(zeile)
    return pd.DataFrame(zeilen)


# ----------------------------------------------------------------------------- Rechnung
def _e_ct_pro_km(basis, km, strompreis):
    """ct/km der E-Autos bei beliebigem Strompreis zwischen 35 und 60 ct/kWh."""
    if not 35 <= strompreis <= 60:
        raise ValueError("Strompreis nur zwischen 35 und 60 ct/kWh (ADAC-Werte)")
    c35, c45, c60 = (basis[f"Ect_{km}_{p}"] for p in STROMPREISE)
    if strompreis <= 45:
        return c35 + (strompreis - 35) / 10 * (c45 - c35)
    return c45 + (strompreis - 45) / 15 * (c60 - c45)


def paare_tabelle(basis, strompreis=35):
    """Gesamtkosten über 5 Jahre und Differenzen je Paar (wie paare_ergebnis.csv)."""
    tabelle = basis[PAAR_SPALTEN].copy()
    for km in KM:
        tabelle[f"V_{km}"] = basis[f"Vct_{km}"] * km * JAHRE / 100
        tabelle[f"E_{km}"] = _e_ct_pro_km(basis, km, strompreis) * km * JAHRE / 100
        tabelle[f"Diff_{km}"] = tabelle[f"E_{km}"] - tabelle[f"V_{km}"]
    tabelle["Aufpreis_E"] = tabelle.Preis_E - tabelle.Preis_V
    return tabelle


def teststatistik(tabelle, km):
    """Gepaarter t-Test (einseitig, H1: E-Auto günstiger), Wilcoxon, 95%-KI – wie paare.py."""
    d = tabelle[f"Diff_{km}"].dropna()
    n = len(d)
    ergebnis = dict(n=n, median=np.nan, mittel=np.nan, guenstiger=0,
                    p_t=np.nan, p_w=np.nan, ki_lo=np.nan, ki_hi=np.nan)
    if n == 0:
        return ergebnis
    ergebnis.update(median=d.median(), mittel=d.mean(), guenstiger=int((d < 0).sum()))
    if n >= 3:
        t, p_zwei = stats.ttest_rel(tabelle.loc[d.index, f"E_{km}"], tabelle.loc[d.index, f"V_{km}"])
        if np.isfinite(t):
            ergebnis["p_t"] = p_zwei / 2 if t < 0 else 1 - p_zwei / 2
        se = d.std(ddof=1) / np.sqrt(n)
        t_krit = stats.t.ppf(0.975, n - 1)
        ergebnis["ki_lo"], ergebnis["ki_hi"] = d.mean() - t_krit * se, d.mean() + t_krit * se
        try:
            ergebnis["p_w"] = stats.wilcoxon(d, alternative="less").pvalue
        except ValueError:      # alle Differenzen identisch
            pass
    return ergebnis


def ergebnis_tabelle(tabelle):
    """Eine Zeile pro Fahrleistung (Tabelle auf Folie 9)."""
    return pd.DataFrame([{"km": km, **teststatistik(tabelle, km)} for km in KM])


def breakeven(zeile):
    """Fahrleistung (km/Jahr), ab der das E-Auto günstiger ist (linear zwischen den ADAC-Stufen).

    10000   = schon bei 10.000 km günstiger (oder früher)
    inf     = auch bei 30.000 km nicht günstiger
    nan     = zu wenige Stützstellen (bei 5 E-Autos gibt es nur den 15.000-km-Wert)
    """
    punkte = [(km, zeile[f"Diff_{km}"]) for km in KM if pd.notna(zeile[f"Diff_{km}"])]
    if len(punkte) < 2:
        return np.nan
    if punkte[0][1] <= 0:
        return float(punkte[0][0])
    for (k1, d1), (k2, d2) in zip(punkte, punkte[1:]):
        if d1 > 0 >= d2:
            return k1 + (k2 - k1) * d1 / (d1 - d2)
    return np.inf


def breakeven_alle(tabelle):
    return tabelle.apply(breakeven, axis=1)


def sensitivitaet(basis, preise=range(35, 61)):
    """Test-Ergebnisse für jeden Strompreis (1-ct-Schritte) und jede Fahrleistung."""
    zeilen = []
    for preis in preise:
        tabelle = paare_tabelle(basis, preis)
        for km in KM:
            s = teststatistik(tabelle, km)
            zeilen.append({"preis": preis, "km": km, **s,
                           "anteil": s["guenstiger"] / s["n"] if s["n"] else np.nan})
    return pd.DataFrame(zeilen)


def kipp_preis(sens, km):
    """Strompreis, bei dem die Median-Differenz von negativ auf positiv wechselt.

    Rückgabe: (Zahl oder None, Text zur Anzeige)
    """
    s = sens[sens.km == km].sort_values("preis")
    x, y = s.preis.to_numpy(float), s["median"].to_numpy(float)
    if y[0] >= 0:
        return None, "schon bei 35 ct/kWh kein Vorteil"
    for i in range(len(x) - 1):
        if y[i] < 0 <= y[i + 1]:
            wert = x[i] + (x[i + 1] - x[i]) * (-y[i]) / (y[i + 1] - y[i])
            return wert, f"≈ {wert:.0f} ct/kWh"
    return None, "über 60 ct/kWh"
