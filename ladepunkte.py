"""Teil Ladeinfrastruktur: öffentliche Ladepunkte und Ladegeschwindigkeit in NRW (9 Regionen).

Seiten 10–15 der Streamlit-Präsentation. Wird von app.py aufgerufen; nutzt dieselben Farben und
dasselbe Zahlenformat wie die Seiten 1–9.

Daten: daten/ladeinfrastruktur_nrw.csv (eine Zeile je Region + "NRW gesamt")
    Bundesnetzagentur, Ladesäulenregister (01.09.2026) – Ladepunkte, Schnelllader, Ladeleistung
    Kraftfahrt-Bundesamt, FZ1.2 (01.01.2026)            – Pkw und Elektroautos (BEV)
    Destatis, Tabelle 12411-0016 (31.12.2025)           – Einwohner
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy import stats

DATEN = Path(__file__).parent / "daten"
NRW = "NRW gesamt"
AUSREISSER = "Kreis Euskirchen"

# Gleiche Farben wie in app.py
GRUEN = "#1F9E89"
ORANGE = "#E07A1F"
DUNKEL = "#16343A"
HELL = "#A7D7CC"
GRAU = "#5B6B70"

SEITEN = [
    "10 · Ladeinfrastruktur: Frage & Daten",
    "11 · Ladeabdeckung",
    "12 · E-Autos je Ladepunkt",
    "13 · Zusammenhang & Hypothese",
    "14 · Ladegeschwindigkeit",
    "15 · Fazit Ladeinfrastruktur",
]


# --------------------------------------------------------------------------- Hilfsfunktionen
def de(zahl, nachkomma=0):
    """Zahl im deutschen Format: 1.234,5 – mit echtem Minuszeichen."""
    text = f"{zahl:,.{nachkomma}f}"
    return text.replace(",", "§").replace(".", ",").replace("§", ".").replace("-", "−")


def delta(zahl, nachkomma=0):
    """Vorzeichen für st.metric: Streamlit erkennt nur das normale Minus als negativ."""
    return ("+" if zahl > 0 else "") + de(zahl, nachkomma).replace("−", "-")


def deutsch(tabelle):
    """Zahlen einer Tabelle als Text im deutschen Format (ganze Zahlen ohne, Kommazahlen mit 2 Nachkommastellen)."""
    tabelle = tabelle.copy()
    for spalte in tabelle.columns:
        if pd.api.types.is_integer_dtype(tabelle[spalte]):
            tabelle[spalte] = tabelle[spalte].map(de)
        elif pd.api.types.is_float_dtype(tabelle[spalte]):
            tabelle[spalte] = tabelle[spalte].map(lambda v: de(v, 2))
    return tabelle


def zeige(fig):
    st.pyplot(fig)
    plt.close(fig)


@st.cache_data
def lade_ladeinfrastruktur():
    return pd.read_csv(DATEN / "ladeinfrastruktur_nrw.csv")


def aufteilen(daten):
    """Gibt (9 Regionen, Zeile NRW gesamt) zurück."""
    return daten[daten.Region != NRW].copy(), daten[daten.Region == NRW].iloc[0]


def korrelation(regionen):
    """Pearson und Spearman: Einwohner je Ladepunkt ↔ BEV-Anteil (p zweiseitig)."""
    x, y = regionen.Einwohner_je_Ladepunkt, regionen.BEV_Anteil_Prozent
    r, p = stats.pearsonr(x, y)
    rho, p_rho = stats.spearmanr(x, y)
    return {"n": len(regionen), "r": r, "p": p, "rho": rho, "p_rho": p_rho}


def balken_werte(ax, balken, werte, nachkomma, einheit=""):
    for b, v in zip(balken, werte):
        ax.text(b.get_width() + ax.get_xlim()[1] * 0.01, b.get_y() + b.get_height() / 2, de(v, nachkomma) + einheit,
                va="center", fontweight="bold", color=DUNKEL, fontsize=11)


def nrw_linie(ax, wert, text, n_balken):
    ax.axvline(wert, color=GRAU, ls="--", lw=1.4)
    ax.text(wert, -0.55, f" {text}", color=GRAU, fontsize=10, va="bottom")


def horizontal_stil(ax):
    ax.grid(axis="x", color="#E3E8E6")
    ax.grid(axis="y", visible=False)
    ax.invert_yaxis()


# --------------------------------------------------------------------------- Originaltabellen (zum Aufklappen)
TABELLEN = {
    1: ("Tabelle 1: Öffentliche Ladeinfrastruktur – NRW und neun Vergleichsregionen",
        [("Ladeeinrichtungen", "Ladeeinrichtungen gesamt", 0, ""),
         ("Ladepunkte", "Ladepunkte gesamt", 0, ""),
         ("Schnellladeeinrichtungen", "Schnellladeeinrichtungen", 0, ""),
         ("Schnellladeanteil_Prozent", "Schnellladeanteil (%)", 2, " %"),
         ("Einwohner", "Einwohner (31.12.2025)", 0, ""),
         ("Einwohner_je_Ladepunkt", "Einwohner je Ladepunkt", 0, "")],
        "Bundesnetzagentur: 01.09.2026 · Einwohner: Destatis, 31.12.2025. Einwohner je Ladepunkt = Einwohner / "
        "öffentliche Ladepunkte (kleiner = mehr Ladepunkte relativ zur Bevölkerung). Schnellladeanteil = "
        "Schnellladeeinrichtungen / alle Ladeeinrichtungen. NRW umfasst alle 53 Kreise/kreisfreien Städte."),
    2: ("Tabelle 2: Elektroautos (BEV) – NRW und ausgewählte Regionen",
        [("Pkw", "Pkw insgesamt", 0, ""),
         ("BEV", "Elektroautos (BEV)", 0, ""),
         ("BEV_Anteil_Prozent", "BEV-Anteil (%)", 2, " %"),
         ("BEV_je_Ladepunkt", "BEV je öffentlichem Ladepunkt", 2, "")],
        "KBA FZ1.2: 01.01.2026 (BEV ohne Plug-in-Hybride) · Ladepunkte: Bundesnetzagentur, 01.09.2026. "
        "BEV je Ladepunkt ist keine tatsächliche Auslastung und berücksichtigt keine privaten Ladestationen."),
    3: ("Tabelle 3: Ladeleistung auf Ladepunkt-Ebene & Load-Sharing – NRW und neun Vergleichsregionen",
        [("Ladepunkte", "Ladepunkte gesamt", 0, ""),
         ("LP_erfasst", "Erfasste LP (bereinigt)", 0, ""),
         ("Normal_bis22kW_Prozent", "Normalladen ≤ 22 kW (%)", 1, " %"),
         ("Schnell_23_149kW_Prozent", "Schnellladen 23–149 kW (%)", 1, " %"),
         ("HPC_ab150kW_Prozent", "Ultraschnell HPC ≥ 150 kW (%)", 1, " %"),
         ("Leistung_Mittel_kW", "Ø Leistung je LP (kW)", 1, ""),
         ("Leistung_Median_kW", "Median je LP (kW)", 0, ""),
         ("LoadSharing_DC_Prozent", "Load-Sharing an DC-Säulen (%)", 1, " %")],
        "Eigene Berechnungen auf Basis des Ladesäulenregisters der Bundesnetzagentur (01.09.2026). Datenabdeckung "
        "nach deterministischer Bereinigung: 98,46 % in der Stichprobe (13.791 von 14.006 LP) bzw. 97,97 % in NRW "
        "gesamt (40.368 von 41.203 LP)."),
}


def tabelle_box(daten, nr):
    """Zugeklappte Box mit einer Originaltabelle aus der Word-Datei, Zahlen im deutschen Format."""
    titel, spalten, hinweis = TABELLEN[nr]
    tabelle = pd.DataFrame({name: [de(v, nk) + einheit for v in daten[spalte]]
                            for spalte, name, nk, einheit in spalten})
    tabelle.index = daten.Region
    tabelle.index.name = "Region"
    with st.expander(f"Tabelle {nr} anzeigen"):
        st.markdown(f"**{titel}**")
        st.table(tabelle)
        st.caption(hinweis)


# --------------------------------------------------------------------------- Seite 10
def seite_frage(daten):
    regionen, nrw = aufteilen(daten)
    st.title("Ladeinfrastruktur: Gibt es genug öffentliche Ladepunkte in NRW?")
    st.markdown("**Projektteil Ladeinfrastruktur: Verfügbarkeit und Ladegeschwindigkeit öffentlicher Ladepunkte**  \n"
                "Neun zufällig gewählte Regionen stehen stellvertretend für die 53 Kreise und kreisfreien Städte in NRW.")

    a, b, c, d = st.columns(4)
    a.metric("Öffentliche Ladepunkte in NRW", de(nrw.Ladepunkte), help="Bundesnetzagentur, 01.09.2026")
    b.metric("Davon in unseren 9 Regionen", de(regionen.Ladepunkte.sum()))
    c.metric("Einwohner je Ladepunkt (NRW)", de(nrw.Einwohner_je_Ladepunkt))
    d.metric("Anteil Elektroautos am Pkw-Bestand (NRW)", f"{de(nrw.BEV_Anteil_Prozent, 2)} %", help="KBA, 01.01.2026")

    st.subheader("Forschungsfrage und Hypothese")
    st.markdown("**Leitfrage:** Besteht in NRW ein statistischer Zusammenhang zwischen dem Anteil batterieelektrischer "
                "Pkw und der relativen öffentlichen Ladeinfrastruktur auf Kreisebene?")
    links, rechts = st.columns(2)
    with links:
        with st.container(border=True):
            st.markdown("**H₁**  \nZwischen dem BEV-Anteil am Pkw-Bestand und den Einwohnern je öffentlichem Ladepunkt "
                        "besteht ein negativer linearer Zusammenhang.")
    with rechts:
        with st.container(border=True):
            st.markdown("**H₀**  \nZwischen dem BEV-Anteil am Pkw-Bestand und den Einwohnern je öffentlichem Ladepunkt "
                        "besteht kein linearer Zusammenhang.")
    st.caption("Test: Pearson-Korrelation, α = 5 %, zusätzlich Spearman-Rangkorrelation · n = 9 Regionen")

    st.subheader("Daten und Kennzahlen")
    quellen = [
        ("Bundesnetzagentur", "Ladesäulenregister, Stand 01.09.2026: Ladeeinrichtungen, Ladepunkte, Nennleistung je Stecker"),
        ("Kraftfahrt-Bundesamt", "FZ1.2, Bestand 01.01.2026: Pkw und Elektroautos (BEV, ohne Plug-in-Hybride)"),
        ("Destatis", "Tabelle 12411-0016: Einwohner je Kreis, Stand 31.12.2025"),
    ]
    for spalte, (titel, text) in zip(st.columns(3), quellen):
        with spalte:
            with st.container(border=True):
                st.markdown(f"**{titel}**  \n{text}")
    st.table(pd.DataFrame({
        "Berechnung": ["BEV / Pkw gesamt × 100", "Einwohner / öffentliche Ladepunkte",
                       "BEV / öffentliche Ladepunkte", "Schnellladeeinrichtungen / alle Ladeeinrichtungen × 100"],
        "Aussage": ["Wie verbreitet sind Elektroautos?", "Ladeangebot im Verhältnis zur Bevölkerung",
                    "Wie viele E-Autos kommen rechnerisch auf einen öffentlichen Ladepunkt?",
                    "Welcher Anteil des Angebots ermöglicht Schnellladen?"],
    }, index=["BEV-Anteil (%)", "Einwohner je Ladepunkt", "BEV je Ladepunkt", "Schnellladeanteil (%)"]))

    with st.expander("Alle Werte der 9 Regionen anzeigen"):
        tabelle = daten[["Region", "Ladepunkte", "Einwohner", "Einwohner_je_Ladepunkt", "Pkw", "BEV",
                         "BEV_Anteil_Prozent", "BEV_je_Ladepunkt", "Schnellladeanteil_Prozent"]].rename(columns={
            "Einwohner_je_Ladepunkt": "Einwohner je LP", "BEV_Anteil_Prozent": "BEV-Anteil (%)",
            "BEV_je_Ladepunkt": "BEV je LP", "Schnellladeanteil_Prozent": "Schnellladeanteil (%)"})
        st.dataframe(deutsch(tabelle), hide_index=True)
        st.caption("„NRW gesamt“ umfasst alle 53 Zulassungsbezirke, nicht nur die neun Regionen. "
                   "BEV-Bestand (Januar) und Ladepunkte (September) stammen aus unterschiedlichen Monaten 2026.")


# --------------------------------------------------------------------------- Seite 11
def chart_einwohner(regionen, nrw):
    d = regionen.sort_values("Einwohner_je_Ladepunkt")
    fig, ax = plt.subplots(figsize=(7, 4.8))
    farben = [ORANGE if v > nrw.Einwohner_je_Ladepunkt else GRUEN for v in d.Einwohner_je_Ladepunkt]
    balken = ax.barh(d.Region, d.Einwohner_je_Ladepunkt, color=farben, height=0.65)
    ax.set_xlim(0, d.Einwohner_je_Ladepunkt.max() * 1.15)
    balken_werte(ax, balken, d.Einwohner_je_Ladepunkt, 0)
    nrw_linie(ax, nrw.Einwohner_je_Ladepunkt, f"NRW: {de(nrw.Einwohner_je_Ladepunkt)}", len(d))
    horizontal_stil(ax)
    ax.set_xlabel("Einwohner je öffentlichem Ladepunkt\n(niedriger = dichteres Ladenetz)")
    ax.legend(handles=[Patch(color=GRUEN, label="besser als NRW"), Patch(color=ORANGE, label="schlechter als NRW")],
              loc="center right", frameon=False, fontsize=10)
    fig.tight_layout()
    return fig


def chart_schnellladeanteil(regionen, nrw):
    d = regionen.sort_values("Schnellladeanteil_Prozent", ascending=False)
    fig, ax = plt.subplots(figsize=(7, 4.8))
    farben = [DUNKEL if v > nrw.Schnellladeanteil_Prozent else HELL for v in d.Schnellladeanteil_Prozent]
    balken = ax.barh(d.Region, d.Schnellladeanteil_Prozent, color=farben, height=0.65)
    ax.set_xlim(0, d.Schnellladeanteil_Prozent.max() * 1.2)
    balken_werte(ax, balken, d.Schnellladeanteil_Prozent, 1, " %")
    nrw_linie(ax, nrw.Schnellladeanteil_Prozent, f"NRW: {de(nrw.Schnellladeanteil_Prozent, 1)} %", len(d))
    horizontal_stil(ax)
    ax.set_xlabel("Anteil Schnellladeeinrichtungen\nan allen öffentlichen Ladeeinrichtungen (%)")
    fig.tight_layout()
    return fig


def seite_abdeckung(daten):
    regionen, nrw = aufteilen(daten)
    st.title("Ladeabdeckung: Viele Ladepunkte heißt nicht dichtes Netz")

    wahl = st.selectbox("Region", regionen.Region.tolist(), index=regionen.Region.tolist().index("Köln"))
    z = regionen.set_index("Region").loc[wahl]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Öffentliche Ladepunkte", de(z.Ladepunkte))
    m2.metric("Einwohner je Ladepunkt", de(z.Einwohner_je_Ladepunkt),
              delta=delta(z.Einwohner_je_Ladepunkt - nrw.Einwohner_je_Ladepunkt) + " ggü. NRW", delta_color="inverse")
    m3.metric("Schnellladeanteil", f"{de(z.Schnellladeanteil_Prozent, 1)} %",
              delta=delta(z.Schnellladeanteil_Prozent - nrw.Schnellladeanteil_Prozent, 1) + " Prozentpunkte ggü. NRW")
    m4.metric("Einwohner", de(z.Einwohner))

    links, rechts = st.columns(2)
    with links:
        st.subheader("Einwohner je Ladepunkt")
        zeige(chart_einwohner(regionen, nrw))
    with rechts:
        st.subheader("Anteil Schnelllader")
        zeige(chart_schnellladeanteil(regionen, nrw))
        st.caption("Gezählt werden hier **Ladeeinrichtungen (Ladesäulen)**, nicht einzelne Ladepunkte. "
                   "Eine Säule hat oft zwei oder mehr Ladepunkte. Die Werte je Ladepunkt stehen auf Seite 14.")

    st.subheader("Erkenntnisse")
    koeln, dus = regionen.set_index("Region").loc["Köln"], regionen.set_index("Region").loc["Düsseldorf"]
    eus = regionen.set_index("Region").loc[AUSREISSER]
    karten = [
        ("Köln vs. Düsseldorf",
         f"Köln hat mit {de(koeln.Ladepunkte)} die meisten Ladepunkte, Düsseldorf ({de(dus.Ladepunkte)}) aber die "
         f"dichtere Versorgung: {de(dus.Einwohner_je_Ladepunkt)} statt {de(koeln.Einwohner_je_Ladepunkt)} Einwohner je Ladepunkt."),
        ("Kreis Euskirchen",
         f"{de(eus.Einwohner_je_Ladepunkt)} Einwohner je Ladepunkt (höchster Wert), aber mit "
         f"{de(eus.Schnellladeanteil_Prozent, 1)} % der höchste Schnellladeanteil: wenige Standorte, dafür schnell."),
        ("NRW-Durchschnitt",
         f"NRW liegt bei {de(nrw.Einwohner_je_Ladepunkt)} Einwohnern je Ladepunkt. Dortmund, Essen und Euskirchen liegen "
         "darüber – der Durchschnitt verdeckt regionale Unterschiede."),
    ]
    for spalte, (titel, text) in zip(st.columns(3), karten):
        with spalte:
            with st.container(border=True):
                st.markdown(f"**{titel}**  \n{text}")
    st.caption("Großstädte wie Düsseldorf und Bonn setzen auf viel Normalladen im Wohnumfeld; Flächenkreise wie "
               "Euskirchen haben weniger Standorte, die aber häufiger auf schnelles Zwischenladen ausgelegt sind. "
               "Private Wallboxen sind nicht enthalten – eine Unterversorgung lässt sich daraus allein nicht ableiten.")
    tabelle_box(daten, 1)


# --------------------------------------------------------------------------- Seite 12
def chart_bev_boxplot(regionen, nrw):
    werte = regionen.BEV_je_Ladepunkt.to_numpy()
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.boxplot([werte], vert=False, widths=0.5, patch_artist=True, showfliers=False,
               boxprops=dict(facecolor=HELL, edgecolor=DUNKEL, linewidth=1.2),
               medianprops=dict(color="black", linewidth=2),
               whiskerprops=dict(color=DUNKEL), capprops=dict(color=DUNKEL))
    rng = np.random.default_rng(3)
    y = 1 + rng.uniform(-0.12, 0.12, len(werte))
    farben = [ORANGE if r == AUSREISSER else DUNKEL for r in regionen.Region]
    ax.scatter(werte, y, s=55, color=farben, zorder=4, edgecolor="white", linewidth=0.8)
    eus = regionen.set_index("Region").loc[AUSREISSER, "BEV_je_Ladepunkt"]
    ax.annotate(f"{AUSREISSER}\n{de(eus, 1)}", (eus, 1), xytext=(0, 22), textcoords="offset points",
                ha="center", va="bottom", color=ORANGE, fontweight="bold", fontsize=11)
    ax.axvline(nrw.BEV_je_Ladepunkt, color=GRAU, ls="--", lw=1.4)
    ax.text(nrw.BEV_je_Ladepunkt, 1.42, f" NRW gesamt: {de(nrw.BEV_je_Ladepunkt, 1)}", color=GRAU, fontsize=10, va="top")
    ax.set_yticks([])
    ax.set_ylim(0.55, 1.45)
    ax.set_xlim(0, werte.max() * 1.1)
    ax.grid(axis="x", color="#E3E8E6")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Elektroautos (BEV) je öffentlichem Ladepunkt (niedriger = bessere Versorgung)")
    fig.tight_layout()
    return fig


def seite_bev(daten):
    regionen, nrw = aufteilen(daten)
    st.title("E-Autos je Ladepunkt: Acht Regionen ähnlich, ein Ausreißer")

    q1, median, q3 = regionen.BEV_je_Ladepunkt.quantile([0.25, 0.5, 0.75])
    eus = regionen.set_index("Region").loc[AUSREISSER]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Median (9 Regionen)", de(median, 1), help="Elektroautos je öffentlichem Ladepunkt")
    m2.metric("Interquartilsabstand", f"{de(q1, 1)} bis {de(q3, 1)}")
    m3.metric("NRW gesamt", de(nrw.BEV_je_Ladepunkt, 1))
    m4.metric(AUSREISSER, de(eus.BEV_je_Ladepunkt, 1),
              help=f"rund {de(eus.BEV_je_Ladepunkt / median, 1)}-mal so viel wie der Median")

    zeige(chart_bev_boxplot(regionen, nrw))
    st.caption("Box = mittlere 50 % der Regionen, schwarzer Strich = Median, Punkte = einzelne Regionen. "
               "BEV je Ladepunkt ist keine gemessene Auslastung und berücksichtigt keine privaten Ladestationen.")

    links, rechts = st.columns([3, 2])
    with links:
        st.subheader("Warum fällt Euskirchen so aus dem Rahmen?")
        st.markdown("Der Extremwert muss **nicht** auf einen Ladeengpass hindeuten. "
                    "Zwei Erklärungen sind denkbar, lassen sich mit unseren Daten aber **nicht belegen**:")
        with st.container(border=True):
            st.markdown("**Vermutung 1 · Private Wallboxen**  \nIm ländlichen Raum könnten private Lademöglichkeiten "
                        "(z. B. Wallboxen in Eigenheimen) stärker verbreitet sein. Sie stehen nicht im Ladesäulenregister "
                        "der Bundesnetzagentur.")
        with st.container(border=True):
            st.markdown("**Vermutung 2 · Flotten- und Leasingzulassungen**  \nFlotten- oder Leasingzulassungen am "
                        "Firmensitz könnten den BEV-Bestand erhöhen. Darauf deutet hin: Euskirchen hat laut KBA ungewöhnlich "
                        "viele neue Pkw (34.054 der Emissionsgruppe Euro 6e gegenüber 9.787 im Nachbarkreis Düren), "
                        "während benachbarte Kreise nur 3,7 bis 4,0 % BEV-Anteil erreichen.")
    with rechts:
        st.subheader("Werte je Region")
        tabelle = regionen.sort_values("BEV_je_Ladepunkt", ascending=False)[
            ["Region", "BEV", "Ladepunkte", "BEV_je_Ladepunkt", "BEV_Anteil_Prozent"]]
        tabelle = tabelle.rename(columns={"BEV_je_Ladepunkt": "BEV je LP", "BEV_Anteil_Prozent": "BEV-Anteil (%)"})
        st.dataframe(deutsch(tabelle), hide_index=True)
    tabelle_box(daten, 2)


# --------------------------------------------------------------------------- Seite 13
def chart_streuung(regionen, nrw, ohne_ausreisser):
    fig, ax = plt.subplots(figsize=(11, 5.2))
    basis = regionen[regionen.Region != AUSREISSER] if ohne_ausreisser else regionen
    x, y = basis.Einwohner_je_Ladepunkt, basis.BEV_Anteil_Prozent
    steigung, achse = np.polyfit(x, y, 1)
    xs = np.linspace(220, 540, 2)
    ax.plot(xs, achse + steigung * xs, color=GRAU, ls="--", lw=1.8)

    for r in regionen.itertuples():
        weg = ohne_ausreisser and r.Region == AUSREISSER
        ax.scatter(r.Einwohner_je_Ladepunkt, r.BEV_Anteil_Prozent, s=80, zorder=4,
                   color="white" if weg else DUNKEL, edgecolor=GRAU if weg else "white", linewidth=1.5)
        links = r.Region in ("Kreis Euskirchen", "Städteregion Aachen", "Dortmund")
        ax.annotate(f"{r.Region}\n({de(r.Einwohner_je_Ladepunkt)} | {de(r.BEV_Anteil_Prozent, 2)} %)",
                    (r.Einwohner_je_Ladepunkt, r.BEV_Anteil_Prozent), xytext=(-10 if links else 10, 4),
                    textcoords="offset points", ha="right" if links else "left", va="center", fontsize=9.5,
                    color=GRAU if weg else DUNKEL)
    ax.scatter(nrw.Einwohner_je_Ladepunkt, nrw.BEV_Anteil_Prozent, marker="D", s=80, color=ORANGE, zorder=5)
    ax.set_xlim(210, 560)
    ax.set_ylim(3.6, 8.2)
    ax.grid(axis="x", color="#E3E8E6")
    ax.set_xlabel("Einwohner je öffentlichem Ladepunkt (niedriger = höhere Ladedichte)")
    ax.set_ylabel("BEV-Anteil am Pkw-Bestand (%)")
    griffe = [Line2D([0], [0], color=GRAU, ls="--", label="Lineare Trendlinie"),
              Line2D([0], [0], marker="o", color="none", markerfacecolor=DUNKEL, markeredgecolor=DUNKEL, ms=8,
                     label=f"Regionen in der Rechnung (n = {len(basis)})"),
              Line2D([0], [0], marker="D", color="none", markerfacecolor=ORANGE, markeredgecolor=ORANGE, ms=8,
                     label="NRW gesamt (nicht in der Rechnung)")]
    if ohne_ausreisser:
        griffe.append(Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor=GRAU, ms=8,
                             label="ausgeschlossen"))
    ax.legend(handles=griffe, loc="upper right", frameon=False, fontsize=10)
    fig.tight_layout()
    return fig


def seite_zusammenhang(daten):
    regionen, nrw = aufteilen(daten)
    st.title("Zusammenhang: Mehr Ladepunkte, mehr E-Autos?")
    ohne = st.toggle(f"Sensitivitätsprüfung: {AUSREISSER} ausschließen", value=False)
    basis = regionen[regionen.Region != AUSREISSER] if ohne else regionen
    k = korrelation(basis)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Regionen", f"n = {k['n']}")
    m2.metric("Pearson r", de(k["r"], 2))
    m3.metric("p-Wert (zweiseitig)", de(k["p"], 3 if k["p"] < 0.1 else 2))
    m4.metric("Spearman ρ", de(k["rho"], 2), help=f"p = {de(k['p_rho'], 2)}")
    if k["p"] < 0.05:
        st.info(f"**Sensitivitätsprüfung:** Ohne {AUSREISSER} wird der negative Zusammenhang deutlich stärker "
                f"und signifikant (r = {de(k['r'], 2)}, p = {de(k['p'], 3)}). Das Ergebnis der Hypothesenprüfung "
                "bleibt aber bei allen neun Regionen: H₀ wird beibehalten.")
    else:
        st.warning(f"**H₀ beibehalten:** Über alle neun Regionen ist der Zusammenhang nur schwach negativ "
                   f"(r = {de(k['r'], 2)}, p = {de(k['p'], 2)}). Ein linearer Zusammenhang lässt sich nicht nachweisen.")

    zeige(chart_streuung(regionen, nrw, ohne))
    st.caption("Beschriftung: (Einwohner je Ladepunkt | BEV-Anteil). Quelle: KBA FZ1.2 (01.01.2026), "
               "Bundesnetzagentur (01.09.2026), Destatis (31.12.2025).")

    links, rechts = st.columns(2)
    with links:
        with st.container(border=True):
            st.markdown("**Was heißt das?**  \nDas Gesamtergebnis hängt an einer einzigen Region. In Städten wie "
                        "Bonn und Düsseldorf geht ein dichtes Ladenetz mit hohen E-Auto-Anteilen einher; Euskirchen "
                        "erreicht trotz geringer Ladedichte ebenfalls einen Spitzenwert (siehe Seite 12).")
    with rechts:
        with st.container(border=True):
            st.markdown("**Vorsicht bei der Deutung**  \nn = 9 bzw. 8 ist sehr klein. Korrelation ist keine "
                        "Kausalität: Ob Ladepunkte E-Autos anziehen oder E-Autos Ladepunkte, zeigt der Test nicht.")


# --------------------------------------------------------------------------- Seite 14
def chart_ladeleistung(daten):
    regionen, nrw = aufteilen(daten)
    d = pd.concat([regionen.sort_values("HPC_ab150kW_Prozent", ascending=False), nrw.to_frame().T])
    teile = [("HPC_ab150kW_Prozent", DUNKEL, "Ultraschnell (HPC) ≥ 150 kW", "white"),
             ("Schnell_23_149kW_Prozent", GRUEN, "Schnellladen 23–149 kW", "white"),
             ("Normal_bis22kW_Prozent", HELL, "Normalladen ≤ 22 kW", DUNKEL)]
    fig, ax = plt.subplots(figsize=(11, 5.4))
    links = np.zeros(len(d))
    for spalte, farbe, name, schrift in teile:
        werte = d[spalte].astype(float).to_numpy()
        ax.barh(d.Region, werte, left=links, color=farbe, height=0.68, label=name)
        for i, (l, v) in enumerate(zip(links, werte)):
            if v >= 5:
                ax.text(l + v / 2, i, f"{de(v, 1)} %", ha="center", va="center", color=schrift, fontsize=10,
                        fontweight="bold")
        links += werte
    ax.axhline(len(d) - 1.5, color=GRAU, lw=0.8)
    beschriftungen = ax.get_yticklabels()
    beschriftungen[-1].set_fontweight("bold")
    ax.set_xlim(0, 100)
    horizontal_stil(ax)
    ax.set_xlabel("Anteil der erfassten öffentlichen Ladepunkte (%)")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False, fontsize=10)
    fig.tight_layout()
    return fig


def chart_mittel_median(daten):
    regionen, nrw = aufteilen(daten)
    d = regionen.sort_values("Leistung_Mittel_kW", ascending=False)
    fig, ax = plt.subplots(figsize=(6, 4.8))
    balken = ax.barh(d.Region, d.Leistung_Mittel_kW, color=GRUEN, height=0.6, label="Mittelwert")
    ax.scatter(d.Leistung_Median_kW, d.Region, marker="|", s=260, color=DUNKEL, linewidths=3, zorder=4, label="Median")
    ax.set_xlim(0, d.Leistung_Mittel_kW.max() * 1.2)
    balken_werte(ax, balken, d.Leistung_Mittel_kW, 1, " kW")
    nrw_linie(ax, nrw.Leistung_Mittel_kW, f"NRW: {de(nrw.Leistung_Mittel_kW, 1)} kW", len(d))
    horizontal_stil(ax)
    ax.set_xlabel("Ladeleistung je Ladepunkt (kW)")
    ax.legend(loc="lower right", frameon=False, fontsize=10)
    fig.tight_layout()
    return fig


def seite_ladegeschwindigkeit(daten):
    regionen, nrw = aufteilen(daten)
    st.title("Ladegeschwindigkeit: Meist 22 kW, Schnelllader teilen sich die Leistung")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Median-Leistung je Ladepunkt", f"{de(nrw.Leistung_Median_kW)} kW", help="in allen 9 Regionen und NRW gleich")
    m2.metric("Mittlere Leistung je Ladepunkt (NRW)", f"{de(nrw.Leistung_Mittel_kW, 1)} kW")
    m3.metric("Ultraschnell-Ladepunkte ≥ 150 kW (NRW)", f"{de(nrw.HPC_ab150kW_Prozent, 1)} %")
    m4.metric("DC-Säulen mit geteilter Leistung (NRW)", f"{de(nrw.LoadSharing_DC_Prozent, 1)} %",
              help="Load-Sharing: Summe der Steckerleistungen > Gesamtleistung der Säule")

    st.subheader("Wie schnell kann man an öffentlichen Ladepunkten laden?")
    zeige(chart_ladeleistung(daten))
    st.caption("Gezählt werden hier **einzelne Ladepunkte**, nicht Ladeeinrichtungen (Ladesäulen) wie auf Seite 11. "
               "Deshalb weichen die Anteile ab, z. B. Kreis Euskirchen: 29,5 % Schnellladesäulen (Seite 11) vs. "
               "30,6 % Ladepunkte über 22 kW (hier: 4,2 % + 26,4 %). Bundesnetzagentur 01.09.2026, nach Bereinigung der "
               "Steckerleistungen (Abdeckung 98,46 % in den 9 Regionen, 97,97 % in NRW).")

    links, rechts = st.columns([3, 2])
    with links:
        st.subheader("Mittelwert vs. Median")
        zeige(chart_mittel_median(daten))
    with rechts:
        st.subheader(" ")
        eus = regionen.set_index("Region").loc[AUSREISSER]
        dus = regionen.set_index("Region").loc["Düsseldorf"]
        st.markdown("Der **Median liegt überall bei 22 kW** (Normalladen). Einige sehr starke Schnelllader ziehen "
                    "den Mittelwert nach oben – die Verteilung ist **rechtsschief**.")
        st.markdown(f"- **{AUSREISSER}:** {de(eus.HPC_ab150kW_Prozent, 1)} % HPC, Ø {de(eus.Leistung_Mittel_kW, 1)} kW – "
                    "gleicht die geringere Zahl an Standorten durch schnelle Lader aus.\n"
                    f"- **Düsseldorf:** {de(dus.Normal_bis22kW_Prozent, 1)} % Normalladen, nur "
                    f"{de(dus.HPC_ab150kW_Prozent, 1)} % HPC – flächendeckendes Laden im Wohnumfeld.")

    st.subheader("Load-Sharing: Die angegebene Spitzenleistung gilt nur, wenn die Säule allein genutzt wird")
    links, rechts = st.columns([2, 3])
    with links:
        wahl = st.selectbox("Region", daten.Region.tolist(), index=len(daten) - 1, key="region_ls")
        wert = daten.set_index("Region").loc[wahl, "LoadSharing_DC_Prozent"]
        st.metric(f"DC-Schnelllader mit geteilter Leistung · {wahl}", f"{de(wert, 1)} %")
        st.progress(float(wert) / 100)
    with rechts:
        st.markdown("Bei vielen Schnellladesäulen übersteigt die Summe der Steckerleistungen die Leistung der Säule "
                    "(z. B. zwei Stecker mit je 300 kW an einer 300-kW-Säule). Das ist **kein Erfassungsfehler**: Die "
                    "Bundesnetzagentur nennt je Stecker die maximale Leistung bei Einzelnutzung.  \n"
                    f"In den 9 Regionen betrifft das {de(regionen.LoadSharing_DC_Prozent.min(), 1)} % "
                    f"(Kreis Mettmann) bis {de(regionen.LoadSharing_DC_Prozent.max(), 1)} % ({AUSREISSER}) der "
                    "Schnellladesäulen. **Für Käufer heißt das:** Lädt nebenan ein zweites Auto, dauert das Laden länger.")

    tabelle_box(daten, 3)
    with st.expander("Datenqualität: Umgang mit fehlenden Steckerleistungen"):
        st.markdown(
            "- Gesamtleistung je Ladeeinrichtung: vollständig (0 % fehlend)\n"
            "- Einzelstecker-Leistung: zunächst bei **671 von 14.006 Ladepunkten (4,79 %)** fehlend – unter der "
            "30-%-Schwelle, daher kein Ausschluss ganzer Datensätze\n"
            "- Keine Mittelwert-Imputation, sondern **deterministische Bereinigung**:\n"
            "  - Ein-Punkt-Säulen (n = 146): Gesamtleistung direkt auf den Ladepunkt übertragen\n"
            "  - Symmetrische Zwei-Punkt-Säulen mit 22 bzw. 44 kW (n = 155): Leistung hälftig aufgeteilt\n"
            "- Ergebnis: **98,46 % Abdeckung** (13.791 von 14.006 Ladepunkten)\n"
            "- Rest (1,54 %): asymmetrische Mischsäulen, nicht eindeutig rekonstruierbar → bei der "
            "Leistungsauswertung ausgeschlossen (Pairwise Deletion)")


# --------------------------------------------------------------------------- Seite 15
def seite_fazit(daten):
    regionen, nrw = aufteilen(daten)
    st.title("Fazit: Das Ladenetz ist regional sehr unterschiedlich")
    alle = korrelation(regionen)
    ohne = korrelation(regionen[regionen.Region != AUSREISSER])
    ergebnisse = [
        ("Ladeabdeckung", f"{de(regionen.Einwohner_je_Ladepunkt.min())} bis {de(regionen.Einwohner_je_Ladepunkt.max())} "
                          f"Einwohner je Ladepunkt (NRW: {de(nrw.Einwohner_je_Ladepunkt)}). Am dichtesten: Düsseldorf, Bonn "
                          "und der ländliche Kreis Borken."),
        ("E-Autos je Ladepunkt", f"Acht Regionen liegen zwischen {de(regionen.BEV_je_Ladepunkt.min(), 1)} und "
                                 f"{de(regionen.BEV_je_Ladepunkt.nlargest(2).iloc[1], 1)}; "
                                 f"{AUSREISSER} fällt mit {de(regionen.BEV_je_Ladepunkt.max(), 1)} heraus."),
        ("Hypothese", f"Mit allen 9 Regionen kein signifikanter Zusammenhang (r = {de(alle['r'], 2)}, p = {de(alle['p'], 2)}); "
                      f"H₀ beibehalten. Ohne Euskirchen (Sensitivitätsprüfung) wäre er signifikant "
                      f"(r = {de(ohne['r'], 2)}, p = {de(ohne['p'], 3)})."),
        ("Ladegeschwindigkeit", f"Typischer öffentlicher Ladepunkt: 22 kW. {de(nrw.HPC_ab150kW_Prozent, 1)} % der "
                                f"Ladepunkte in NRW schaffen ≥ 150 kW, oft mit geteilter Leistung."),
    ]
    links, rechts = st.columns([3, 2])
    with links:
        for titel, text in ergebnisse:
            with st.container(border=True):
                a, b = st.columns([1, 2])
                a.markdown(f"**{titel}**")
                b.markdown(text)
    with rechts:
        with st.container(border=True):
            st.markdown("**Grenzen unserer Daten**\n"
                        "- Nur öffentliche Ladepunkte, keine privaten Wallboxen\n"
                        "- Keine Auslastungsdaten: „BEV je Ladepunkt“ ist eine Rechengröße\n"
                        "- Stichtage unterschiedlich (KBA Januar, BNetzA September 2026)\n"
                        "- 9 von 53 Regionen, n sehr klein")
        with st.container(border=True):
            st.markdown("**Verbindung zur Wirtschaftlichkeit**  \nWer zu Hause laden kann, zahlt rund 35 ct/kWh. "
                        "Wer auf öffentliche Ladepunkte angewiesen ist, zahlt meist 50–60 ct/kWh – ab ≈ 44 ct/kWh ist "
                        "laut Wirtschaftlichkeitsteil meist der Verbrenner günstiger (Seite 5).")

    with st.expander("Quellen"):
        st.markdown(
            "- Bundesnetzagentur (2026): Ladesäulenregister – Liste der Ladesäulen, Datenstand 01.09.2026 "
            "(Datei Ladesaeulenregister_BNetzA_2026-09-01.csv, Zugriff 29.10.2026)\n"
            "- Kraftfahrt-Bundesamt (2026): Fahrzeugzulassungen FZ1, Tabellenblatt FZ1.2, Stand 01.01.2026 "
            "(Zugriff 29.10.2026)\n"
            "- Statistisches Bundesamt (Destatis): GENESIS-Online, Tabelle 12411-0016, Bevölkerungsstand 31.12.2025 "
            "(Zugriff 11.11.2026)\n"
            "- Eigene Auswertung: Python, pandas, SciPy, Matplotlib, Streamlit")


SEITEN_FUNKTIONEN = [seite_frage, seite_abdeckung, seite_bev, seite_zusammenhang, seite_ladegeschwindigkeit, seite_fazit]


def zeige_seite(seite, daten):
    SEITEN_FUNKTIONEN[SEITEN.index(seite)](daten)
