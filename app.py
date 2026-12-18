"""E-Auto oder Verbrenner: Was lohnt sich wirklich?  –  Streamlit-Präsentation.

Start:  streamlit run app.py
Navigation über die Seitenleiste oder die Knöpfe unten ("Zurück" / "Weiter").
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from scipy import stats

import auswertung as aw
import ladepunkte as lp

# --------------------------------------------------------------------------- Farben
GRUEN = "#1F9E89"      # E-Auto günstiger
ORANGE = "#E07A1F"     # Verbrenner günstiger
DUNKEL = "#16343A"
HELL = "#A7D7CC"
GRAU = "#5B6B70"

plt.rcParams.update({
    "font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#888888", "axes.labelcolor": GRAU, "xtick.color": GRAU, "ytick.color": GRAU,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#E3E8E6", "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white",
})

SEITEN = [
    "1 · Ausgangslage",
    "2 · Daten & Methode",
    "3 · Ergebnisse",
    "4 · Break-even",
    "5 · Strompreis",
    "6 · Segmente",
    "7 · Robustheit & Langzeit",
    "8 · Limitationen",
    "9 · Empfehlung & Ausblick",
] + lp.SEITEN


# --------------------------------------------------------------------------- Hilfsfunktionen
def de(zahl, nachkomma=0, vorzeichen=False):
    """Zahl im deutschen Format: 1.234,5 – mit echtem Minuszeichen."""
    text = f"{zahl:+,.{nachkomma}f}" if vorzeichen else f"{zahl:,.{nachkomma}f}"
    return text.replace(",", "§").replace(".", ",").replace("§", ".").replace("-", "−")


def eur(zahl, vorzeichen=False):
    return de(zahl, 0, vorzeichen) + " €"


def pfmt(p):
    if pd.isna(p):
        return "–"
    if p < 0.001:
        return "< 0,001"
    return de(p, 3 if p < 0.01 else 2)


def kurz(name, woerter=3):
    return " ".join(name.split()[:woerter])


def euro_achse(ax, achse="y"):
    formatter = FuncFormatter(lambda v, _: de(v))
    (ax.yaxis if achse == "y" else ax.xaxis).set_major_formatter(formatter)


def zeige(fig):
    st.pyplot(fig)
    plt.close(fig)


def ergebnis_anzeige(erg):
    """Ergebnistabelle (Folie 9) als formatierte Tabelle."""
    zeilen = []
    for _, r in erg.iterrows():
        signifikant = pd.notna(r["p_t"]) and r["p_t"] < 0.05
        zeilen.append({
            "km pro Jahr": de(r["km"]),
            "Median-Differenz": eur(r["median"], True) if pd.notna(r["median"]) else "–",
            "E-Auto günstiger": f"{int(r['guenstiger'])} von {int(r['n'])}",
            "p (einseitig)": pfmt(r["p_t"]),
            "H₀ verworfen?": "ja" if signifikant else "nein",
        })
    return pd.DataFrame(zeilen).set_index("km pro Jahr")


def be_text(be):
    if pd.isna(be):
        return "nicht berechenbar (zu wenige Werte)"
    if np.isinf(be):
        return "über 30.000 km"
    if be <= 10000:
        return "≤ 10.000 km"
    return f"≈ {de(round(be, -2))} km"


@st.cache_data
def laden():
    fahrzeuge = aw.lade_fahrzeuge()
    basis = aw.paare_basis(fahrzeuge)
    return basis, aw.sensitivitaet(basis), aw.lade_bev_je_ladepunkt(), len(fahrzeuge[35])


# --------------------------------------------------------------------------- Seite 1
def seite_ausgangslage(basis):
    st.title("E-Auto oder Verbrenner: Was lohnt sich wirklich?")
    st.markdown("**Wirtschaftlichkeitsvergleich von 54 Modellpaaren auf Basis der ADAC-Autokosten**  \n"
                "Datenkompetenz in Unternehmen · WS 2026/27")

    tabelle = aw.paare_tabelle(basis, 35)
    a, b, c = st.columns(3)
    a.metric("Aufpreis des E-Autos beim Kauf", eur(round(tabelle.Aufpreis_E.median(), -2), True),
             help="Median über 54 Modellpaare")
    b.metric("Jahresfahrleistung eines Pkw in Deutschland", "12.309 km", help="Kraftfahrt-Bundesamt 2024")
    c.metric("Haltedauer in der ADAC-Kostenrechnung", "5 Jahre")

    st.info("**Missstand:** Kaufentscheidungen orientieren sich am Anschaffungspreis, obwohl über die Haltedauer "
            "weitere Kosten anfallen: Wertverlust, Versicherung, Steuer, Werkstatt und Energie.")

    st.subheader("Forschungsfrage und Hypothese")
    st.markdown("**Leitfrage:** Lohnt sich ein E-Auto finanziell gegenüber einem vergleichbaren Verbrenner – "
                "und ab welcher Fahrleistung?")
    links, rechts = st.columns(2)
    with links:
        with st.container(border=True):
            st.markdown("**H₁**  \nBei 15.000 km pro Jahr sind die Gesamtkosten über 5 Jahre bei E-Autos niedriger "
                        "als bei Verbrennern derselben Modellreihe.")
    with rechts:
        with st.container(border=True):
            st.markdown("**H₀**  \nBei 15.000 km pro Jahr gibt es keinen Unterschied in den Gesamtkosten über 5 Jahre.")
    st.caption("Test: gepaarter t-Test, einseitig, α = 5 % · zusätzlich Wilcoxon-Test · "
               "geprüft auch bei 10.000, 20.000 und 30.000 km")


# --------------------------------------------------------------------------- Seite 2
def seite_daten(basis, n_fahrzeuge):
    st.title("Daten und Methode")
    schritte = [
        ("1 · Sammeln", "ADAC-Autokostenrechnung (PDF), Stand Okt. 2026"),
        ("2 · Extrahieren", f"PDF-Scraping in eine CSV mit {n_fahrzeuge} Fahrzeugen"),
        ("3 · Explorieren", "Typen, fehlende Werte, Duplikate, Ausreißer"),
        ("4 · Bereinigen", "Namen ergänzt, Schlüssel Name + Preis, Kraftstoffpreise"),
    ]
    for spalte, (titel, text) in zip(st.columns(4), schritte):
        with spalte:
            with st.container(border=True):
                st.markdown(f"**{titel}**  \n{text}")
    st.caption("249 E-Autos · 232 Verbrenner · 100 Plug-in-Hybride · 2 Wasserstoff. Kosten in ct/km bei "
               "10.000 / 15.000 / 20.000 / 30.000 km pro Jahr – inkl. Wertverlust, Versicherung, Steuer, "
               "Werkstatt, Energie (Strom 35 ct/kWh, Laden zu Hause).")

    st.subheader("54 Paare aus derselben Modellreihe")
    links, rechts = st.columns(2)
    with links:
        st.markdown("**Paarregel (vor der Auswertung festgelegt)**\n"
                    "- Gleiche Modellreihe und Karosserie\n"
                    "- Jeweils die günstigste Variante\n"
                    "- Benziner vor Diesel (13 Paare mit Diesel)\n"
                    "- Vom Kleinwagen bis zum Bus\n"
                    "- Ausgeschlossen: Vito kompakt vs. eVito lang (Karosserie nicht vergleichbar)")
        st.caption("Warum Paare? E-Autos in der ADAC-Liste sind im Schnitt teurere Autos. Ein Vergleich aller "
                   "E-Autos mit allen Verbrennern wäre verzerrt.")
    with rechts:
        tabelle = aw.paare_tabelle(basis, 35)
        golf = tabelle[tabelle.E_Auto.str.contains("ID.3")].iloc[0]
        st.markdown("**Beispiel: VW Golf 1.5 TSI vs. VW ID.3 (50 kWh), 15.000 km pro Jahr**")
        beispiel = pd.DataFrame(
            {"Golf": [eur(golf.Preis_V), f"{de(basis.loc[golf.name, 'Vct_15000'], 1)} ct", eur(golf.V_15000)],
             "ID.3": [eur(golf.Preis_E), f"{de(basis.loc[golf.name, 'Ect_15000_35'], 1)} ct", eur(golf.E_15000)]},
            index=["Kaufpreis", "Kosten pro km", "Gesamt 5 Jahre"])
        st.table(beispiel)
        wer = "Golf" if golf.Diff_15000 > 0 else "ID.3"
        st.caption(f"Gesamtkosten = ct/km × km pro Jahr × 5 / 100 · Differenz: {eur(golf.Diff_15000, True)} "
                   f"→ hier ist der {wer} günstiger")

    with st.expander("Alle 54 Paare anzeigen"):
        segment = st.selectbox("Segment", ["Alle"] + aw.SEGMENTE)
        zeigen = tabelle if segment == "Alle" else tabelle[tabelle.Segment == segment]
        zeigen = zeigen[["Segment", "E_Auto", "Verbrenner", "Aufpreis_E"]].rename(
            columns={"E_Auto": "E-Auto", "Aufpreis_E": "Aufpreis E-Auto (€)"})
        st.dataframe(zeigen, hide_index=True)


# --------------------------------------------------------------------------- Seite 3
def chart_paare(tabelle, km):
    d = tabelle.set_index("E_Auto")[f"Diff_{km}"].dropna().sort_values()
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.bar(range(len(d)), d.values, color=[GRUEN if v < 0 else ORANGE for v in d.values], width=0.8)
    ax.axhline(0, color="#444444", lw=1)
    median = d.median()
    ax.axhline(median, color=DUNKEL, lw=1.6, ls="--")
    ax.text(len(d) * 0.58, median - d.abs().max() * 0.03, f"Median {eur(median, True)}", ha="center", va="top",
            color=DUNKEL, fontsize=11, fontweight="bold", bbox=dict(facecolor="white", edgecolor="none", pad=1.5))
    for i in list(range(min(3, len(d)))) + list(range(max(3, len(d) - 3), len(d))):
        v = d.values[i]
        ax.annotate(kurz(d.index[i]), (i, v), xytext=(0, -5 if v < 0 else 5), textcoords="offset points",
                    rotation=90, ha="center", va="top" if v < 0 else "bottom", fontsize=9, color=GRAU)
    ax.set_xticks([])
    ax.set_xlim(-1, len(d))
    ax.margins(y=0.2)
    ax.set_xlabel("Modellpaare, sortiert nach Differenz")
    ax.set_ylabel("Differenz über 5 Jahre (€)\nE-Auto − Verbrenner")
    euro_achse(ax)
    ax.legend(handles=[Patch(color=GRUEN, label="E-Auto günstiger"), Patch(color=ORANGE, label="Verbrenner günstiger")],
              loc="upper left", frameon=False)
    fig.tight_layout()
    return fig


def seite_ergebnisse(basis):
    st.title("Ergebnisse: Wann ist das E-Auto günstiger?")
    c1, c2 = st.columns(2)
    km = c1.select_slider("Fahrleistung (km pro Jahr)", options=aw.KM, value=15000, format_func=de)
    preis = c2.slider("Strompreis (ct/kWh)", 35, 60, 35, help="ADAC-Werte bei 35, 45 und 60 ct, dazwischen linear interpoliert")
    c3, c4 = st.columns(2)
    antrieb = c3.radio("Verbrenner-Paare", ["Alle", "Nur Benziner", "Nur Diesel"], horizontal=True)
    with c4.expander("Segmente filtern"):
        segmente = st.multiselect("Segmente", aw.SEGMENTE, default=aw.SEGMENTE)

    tabelle = aw.paare_tabelle(basis, preis)
    tabelle = tabelle[tabelle.Segment.isin(segmente)]
    if antrieb == "Nur Benziner":
        tabelle = tabelle[tabelle.Antrieb_V != "D"]
    elif antrieb == "Nur Diesel":
        tabelle = tabelle[tabelle.Antrieb_V == "D"]

    s = aw.teststatistik(tabelle, km)
    if s["n"] == 0:
        st.warning("Mit diesen Filtern bleiben keine Paare übrig.")
        return
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("E-Auto günstiger", f"{s['guenstiger']} von {s['n']} Paaren")
    m2.metric("Median-Differenz", eur(s["median"], True), help="negativ = E-Auto günstiger")
    m3.metric("Mittlere Differenz", eur(s["mittel"], True))
    m4.metric("p-Wert (t-Test, einseitig)", pfmt(s["p_t"]))
    if pd.isna(s["p_t"]):
        st.info("Zu wenige Paare für einen Test.")
    elif s["p_t"] < 0.05:
        st.success(f"**H₀ verworfen:** Bei {de(km)} km pro Jahr und {preis} ct/kWh ist das E-Auto signifikant günstiger "
                   f"(Wilcoxon p {pfmt(s['p_w'])}; 95 %-KI der mittleren Differenz: "
                   f"{eur(s['ki_lo'], True)} bis {eur(s['ki_hi'], True)}).")
    else:
        st.warning(f"**H₀ nicht verworfen:** Bei {de(km)} km pro Jahr und {preis} ct/kWh gibt es keinen "
                   f"signifikanten Vorteil für das E-Auto (Wilcoxon p {pfmt(s['p_w'])}).")

    st.subheader("Jeder Balken ist ein Modellpaar")
    zeige(chart_paare(tabelle, km))

    st.subheader("Alle Fahrleistungen im Vergleich")
    st.table(ergebnis_anzeige(aw.ergebnis_tabelle(tabelle)))
    with st.expander("Einzelne Paare anzeigen"):
        liste = tabelle[["Segment", "E_Auto", "Verbrenner", "Aufpreis_E", f"Diff_{km}"]].sort_values(f"Diff_{km}")
        liste = liste.rename(columns={"E_Auto": "E-Auto", "Aufpreis_E": "Aufpreis (€)",
                                      f"Diff_{km}": "Differenz 5 Jahre (€)"})
        st.dataframe(liste.round(0), hide_index=True)


# --------------------------------------------------------------------------- Seite 4
def chart_breakeven(zeile, be):
    km_ok = [km for km in aw.KM if pd.notna(zeile[f"E_{km}"])]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(km_ok, [zeile[f"V_{km}"] for km in km_ok], color=ORANGE, lw=3, marker="o", ms=8,
            label=f"Verbrenner: {kurz(zeile['Verbrenner'], 3)}")
    ax.plot(km_ok, [zeile[f"E_{km}"] for km in km_ok], color=GRUEN, lw=3, marker="o", ms=8,
            label=f"E-Auto: {kurz(zeile['E_Auto'], 3)}")
    if pd.notna(be) and np.isfinite(be) and be > 10000:
        ax.axvline(be, color=GRAU, ls="--", lw=1.6, label=f"Break-even {be_text(be)}")
    ax.set_xticks(aw.KM)
    euro_achse(ax, "x")
    euro_achse(ax, "y")
    ax.set_xlabel("km pro Jahr")
    ax.set_ylabel("Gesamtkosten über 5 Jahre (€)")
    ax.grid(axis="x", color="#E3E8E6")
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    return fig


def chart_breakeven_verteilung(be):
    reihenfolge = ["bis 10.000", "10–15 Tsd.", "15–20 Tsd.", "20–30 Tsd.", "über 30.000"]

    def klasse(b):
        if pd.isna(b):
            return None
        if b <= 10000:
            return reihenfolge[0]
        if b <= 15000:
            return reihenfolge[1]
        if b <= 20000:
            return reihenfolge[2]
        if b <= 30000:
            return reihenfolge[3]
        return reihenfolge[4]

    anzahl = be.map(klasse).value_counts().reindex(reihenfolge, fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 4.6))
    balken = ax.bar(anzahl.index, anzahl.values, color=GRUEN, width=0.65)
    for b, v in zip(balken, anzahl.values):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.3, str(v), ha="center", fontweight="bold", color=DUNKEL)
    ax.set_xlabel("Break-even (km pro Jahr)")
    ax.set_ylabel("Anzahl Paare")
    ax.margins(y=0.15)
    plt.setp(ax.get_xticklabels(), fontsize=10)
    fig.tight_layout()
    return fig


def seite_breakeven(basis):
    st.title("Break-even: Ab welcher Fahrleistung lohnt sich das E-Auto?")
    preis = st.slider("Strompreis (ct/kWh)", 35, 60, 35, key="preis_be")
    tabelle = aw.paare_tabelle(basis, preis).reset_index(drop=True)
    standard = int(tabelle.index[tabelle.E_Auto.str.contains("ID.3")][0])
    beschriftung = [f"{r.E_Auto}  vs.  {r.Verbrenner}" for r in tabelle.itertuples()]
    wahl = st.selectbox("Modellpaar", list(range(len(tabelle))), index=standard, format_func=lambda i: beschriftung[i])
    zeile = tabelle.loc[wahl]
    be = aw.breakeven(zeile)

    links, rechts = st.columns([3, 2])
    with links:
        zeige(chart_breakeven(zeile, be))
    with rechts:
        st.metric("Break-even", be_text(be), help="linear zwischen den ADAC-Stufen interpoliert")
        st.metric("Aufpreis beim Kauf", eur(zeile.Aufpreis_E, True))
        st.metric("Differenz bei 15.000 km (5 Jahre)", eur(zeile.Diff_15000, True), help="negativ = E-Auto günstiger")
        if pd.notna(zeile.Diff_15000):
            st.caption("Bei 15.000 km ist das E-Auto günstiger." if zeile.Diff_15000 < 0
                       else "Bei 15.000 km ist der Verbrenner günstiger.")

    st.subheader("Über alle Paare")
    alle = aw.breakeven_alle(tabelle)
    links, rechts = st.columns([3, 2])
    with links:
        zeige(chart_breakeven_verteilung(alle))
    with rechts:
        median = alle.dropna().median()
        st.metric("Median-Break-even", be_text(median), help=f"{alle.notna().sum()} von {len(alle)} Paaren "
                  "(bei 5 E-Autos gibt es nur den 15.000-km-Wert)")
        st.caption(f"Bei {preis} ct/kWh. Zum Vergleich: Ein Pkw fährt in Deutschland im Schnitt 12.309 km pro Jahr.")


# --------------------------------------------------------------------------- Seite 5
def chart_strompreis(sens, preis_marker):
    farben = {10000: "#9AA5A8", 15000: ORANGE, 20000: GRUEN, 30000: DUNKEL}
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.axhspan(0, 1e5, color=ORANGE, alpha=0.06)
    ax.axhspan(-1e5, 0, color=GRUEN, alpha=0.06)
    endpunkte = {}
    for km, farbe in farben.items():
        s = sens[sens.km == km].sort_values("preis")
        ax.plot(s.preis, s["median"], color=farbe, lw=2.6)
        signifikant = s.p_t < 0.05
        ax.scatter(s.preis[signifikant], s["median"][signifikant], color=farbe, s=34, zorder=3)
        endpunkte[km] = s["median"].iloc[-1]
    # Endbeschriftung mit Mindestabstand, damit sich nahe Linien nicht überdecken
    y_alt = None
    for km in sorted(endpunkte, key=endpunkte.get, reverse=True):
        y = endpunkte[km] if y_alt is None else min(endpunkte[km], y_alt - 650)
        ax.text(60.5, y, f"{de(km)} km", color=farben[km], va="center", fontweight="bold", fontsize=11)
        y_alt = y
    ax.axhline(0, color="#444444", lw=1)
    ax.axvline(preis_marker, color=GRAU, ls="--", lw=1.4)
    ax.set_xlim(34.5, 64.5)
    ax.set_ylim(-9500, 6500)
    ax.text(35.6, -9000, "E-Auto günstiger", color=GRUEN, fontweight="bold", va="bottom")
    ax.text(35.6, 6000, "Verbrenner günstiger", color=ORANGE, fontweight="bold", va="top")
    ax.set_xlabel("Strompreis (ct/kWh)")
    ax.set_ylabel("Median-Differenz über 5 Jahre (€)\nE-Auto − Verbrenner")
    euro_achse(ax)
    ax.grid(axis="x", color="#E3E8E6")
    ax.legend(handles=[Line2D([0], [0], marker="o", color="none", markerfacecolor=GRAU, markeredgecolor=GRAU,
                              label="gefüllter Punkt: signifikant günstiger (p < 0,05)")],
              loc="lower right", frameon=False, fontsize=10)
    fig.tight_layout()
    return fig


def seite_strompreis(basis, sens):
    st.title("Strompreis: Ab wann kippt der Vorteil?")
    st.markdown("Der ADAC rechnet mit **35 ct/kWh (Laden zu Hause)**. Öffentliches Laden kostet meist **50–60 ct/kWh**.")
    preis = st.slider("Strompreis (ct/kWh)", 35, 60, 35, key="preis_sp")
    zeige(chart_strompreis(sens, preis))

    links, rechts = st.columns(2)
    with links:
        st.markdown(f"**Ergebnis bei {preis} ct/kWh**")
        st.table(ergebnis_anzeige(aw.ergebnis_tabelle(aw.paare_tabelle(basis, preis))))
    with rechts:
        st.markdown("**Ab diesem Strompreis ist im mittleren Paar der Verbrenner günstiger**")
        kipp = pd.DataFrame({"Fahrleistung": [f"{de(km)} km" for km in aw.KM],
                             "Median-Differenz wird positiv": [aw.kipp_preis(sens, km)[1] for km in aw.KM]}).set_index("Fahrleistung")
        st.table(kipp)
        st.caption("Zwischen den ADAC-Stufen (35 / 45 / 60 ct/kWh) linear interpoliert; an den Stufen selbst exakt.")


# --------------------------------------------------------------------------- Seite 6
def chart_segmente(basis, km):
    farben = {35: HELL, 45: GRUEN, 60: DUNKEL}
    versatz = {35: -0.27, 45: 0.0, 60: 0.27}
    rng = np.random.default_rng(1)
    fig, ax = plt.subplots(figsize=(11, 5))
    for preis in aw.STROMPREISE:
        tabelle = aw.paare_tabelle(basis, preis)
        for i, segment in enumerate(aw.SEGMENTE):
            d = tabelle.loc[tabelle.Segment == segment, f"Diff_{km}"].dropna().to_numpy()
            if len(d) == 0:
                continue
            x = i + versatz[preis]
            ax.boxplot([d], positions=[x], widths=0.22, patch_artist=True, showfliers=False,
                       boxprops=dict(facecolor=farben[preis], edgecolor=DUNKEL, linewidth=1.2),
                       medianprops=dict(color="black", linewidth=2),
                       whiskerprops=dict(color=DUNKEL), capprops=dict(color=DUNKEL))
            ax.scatter(x + rng.uniform(-0.05, 0.05, len(d)), d, s=12, color="#444444", alpha=0.55, zorder=4)
    ax.axhline(0, color="#444444", lw=1)
    tabelle35 = aw.paare_tabelle(basis, 35)
    namen = [f"{s}\n(n={int(tabelle35.loc[tabelle35.Segment == s, f'Diff_{km}'].notna().sum())})" for s in aw.SEGMENTE]
    ax.set_xticks(range(len(aw.SEGMENTE)))
    ax.set_xticklabels(namen, fontsize=10)
    ax.set_ylabel("Differenz über 5 Jahre (€)\nE-Auto − Verbrenner")
    euro_achse(ax)
    ax.legend(handles=[Patch(facecolor=farben[p], edgecolor=DUNKEL, label=f"{p} ct/kWh") for p in aw.STROMPREISE],
              loc="upper left", frameon=False, ncol=3)
    fig.tight_layout()
    return fig


def seite_segmente(basis):
    st.title("Segmente: Je höher der Aufpreis, desto schlechter für das E-Auto")
    km = st.select_slider("Fahrleistung (km pro Jahr)", options=aw.KM, value=15000, format_func=de, key="km_seg")
    zeige(chart_segmente(basis, km))
    st.caption("Box = mittlere 50 % der Paare, schwarzer Strich = Median, Punkte = einzelne Paare. "
               "Die Segmente sind klein (4 bis 11 Paare) – nur als Tendenz lesen.")

    tabelle = aw.paare_tabelle(basis, 35)
    gueltig = tabelle.dropna(subset=[f"Diff_{km}"])
    rho = stats.spearmanr(gueltig.Aufpreis_E, gueltig[f"Diff_{km}"])[0]
    links, rechts = st.columns(2)
    links.metric("Spearman-Korrelation: Aufpreis ↔ Kostendifferenz", f"ρ = {de(rho, 2)}",
                 help=f"bei {de(km)} km pro Jahr und 35 ct/kWh")
    van = tabelle[tabelle.Verbrenner.str.contains("Combo|Rifter|Berlingo")]
    rechts.metric("Hochdach-Vans (Combo, Rifter, Berlingo): Aufpreis",
                  f"{eur(van.Aufpreis_E.min())} bis {eur(van.Aufpreis_E.max())}")
    st.caption("Korrelation ist keine Kausalität. Bei Hochdach-Vans holt das E-Auto den Aufpreis in 5 Jahren nicht auf.")


# --------------------------------------------------------------------------- Seite 7
def seite_robustheit(basis):
    st.title("Robustheit und Langzeit-Szenario")
    links, rechts = st.columns(2)

    with links:
        st.subheader("Mit ADAC-Paaren wird der Vorteil größer")
        eigene = [aw.teststatistik(aw.paare_tabelle(basis, 35), km)["median"] for km in aw.KM]
        adac = [-225, -2213, -4100, -7800]          # Ergebnis der ADAC-Zuordnung (n = 115 Verbrenner), Folie 10
        x = np.arange(len(aw.KM))
        fig, ax = plt.subplots(figsize=(6, 4.4))
        ax.bar(x - 0.2, eigene, 0.38, color=DUNKEL, label="Unsere Paarregel (n = 54)")
        ax.bar(x + 0.2, adac, 0.38, color=HELL, label="ADAC-Zuordnung (n = 115 Verbrenner)")
        ax.axhline(0, color="#444444", lw=1)
        ax.set_xticks(x)
        ax.set_xticklabels([de(km) for km in aw.KM])
        ax.set_xlabel("km pro Jahr")
        ax.set_ylabel("Median-Differenz (€)")
        euro_achse(ax)
        ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1)
        fig.tight_layout()
        zeige(fig)
        st.caption("Gleiche Richtung, andere Stärke. Ab 15.000 km signifikant bei beiden Methoden; "
                   "10.000 km ist nicht robust – kippt je nach Paarbildung. "
                   "(ADAC-Zuordnung: feste Werte aus der separaten Auswertung.)")

    with rechts:
        st.subheader("Nach 10 Jahren holt der ID.3 den Golf ein")
        namen = ["5 Jahre\n(ADAC)", "10 J.: Restwert\ngünstig für E", "10 J.: Restwert\ngleich", "10 J.: Restwert\nungünstig für E"]
        zehn = [2750, -2036, -336, 3063]
        fuenfzehn = [1650, -4921, -3222, 178]
        x = np.arange(4)
        fig, ax = plt.subplots(figsize=(6, 4.4))
        ax.bar(x - 0.2, zehn, 0.38, color=HELL, label="10.000 km pro Jahr")
        ax.bar(x + 0.2, fuenfzehn, 0.38, color=DUNKEL, label="15.000 km pro Jahr")
        ax.axhline(0, color="#444444", lw=1)
        ax.set_xticks(x)
        ax.set_xticklabels(namen, fontsize=9)
        ax.set_ylabel("Differenz ID.3 − Golf (€)")
        euro_achse(ax)
        ax.legend(frameon=False, fontsize=10, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1)
        fig.tight_layout()
        zeige(fig)
        st.caption("Szenario-Rechnung, keine Messung: Jahre 1–5 sind ADAC-Werte, Jahre 6–10 fortgeschrieben. "
                   "Den Ausschlag gibt der unbekannte Restwert. (Feste Werte aus der Langzeit-Rechnung.)")
        st.metric("Betriebskosten pro Jahr ab Jahr 6 (ID.3 vs. Golf, 15.000 km)", "−1.140 €")


# --------------------------------------------------------------------------- Seite 8
def seite_limitationen():
    st.title("Limitationen: Was unsere Analyse nicht zeigen kann")
    karten = [
        ("Datenquelle", "Nur ADAC-Modellrechnung, Stand Okt. 2026; WLTP-Verbrauch; 121 Werkstattkosten geschätzt"),
        ("Zeitraum", "ADAC-Daten nur 5 Jahre; 10 Jahre nur als Szenario für ein Paar – Restwert alter E-Autos unbekannt"),
        ("Laden", "Basis 35 ct/kWh (zu Hause); ab ≈ 44 ct/kWh kippt das Ergebnis → Teil Ladeinfrastruktur"),
        ("Stichprobe", "ADAC-Auswahl ist keine Zufallsstichprobe (Sampling Bias); p-Werte gelten nur für diese Auswahl"),
        ("Methode", "Paare nicht perfekt gleich; 13 Diesel-Paare (große Modelle) tragen das 15.000-km-Ergebnis mit"),
        ("Hypothese", "Verschleiß lässt sich nicht getrennt prüfen – ADAC liefert nur Gesamtkosten"),
    ]
    for i in range(0, len(karten), 2):
        for spalte, (titel, text) in zip(st.columns(2), karten[i:i + 2]):
            with spalte:
                with st.container(border=True):
                    st.markdown(f"**{titel}**  \n{text}")

    with st.expander("Bias-Reflexion"):
        st.markdown(
            "| Bias | Wo bei uns? | Gegenmaßnahme |\n|---|---|---|\n"
            "| Sampling | ADAC wählt die Modelle aus, keine Zufallsstichprobe | Aussagen nur für diese Auswahl |\n"
            "| Confirmation | Gefahr, passende Paare auszusuchen | Paarregel vorab festgelegt; Golf/ID.3 gezeigt, obwohl es H₁ widerspricht |\n"
            "| Measurement | Modellrechnung (WLTP-Verbrauch, geschätzte Werkstattkosten), kein echtes Fahrverhalten | Als Limitation benannt |\n"
            "| Exclusion | Vito/eVito ausgeschlossen; 33 Fahrzeuge nur mit 15.000-km-Wert | Ausschluss begründet; fehlende Werte nicht aufgefüllt |\n"
            "| Historical | Preise und Steuerregeln Stand Okt. 2026 (z. B. Kfz-Steuerbefreiung bis 2035) | Gilt für Neuwagen und diesen Stand |")


# --------------------------------------------------------------------------- Seite 9
def chart_ladepunkte(bev):
    regionen = bev[bev.Region != "NRW gesamt"].sort_values("BEV_je_Ladepunkt", ascending=False)
    nrw = float(bev.loc[bev.Region == "NRW gesamt", "BEV_je_Ladepunkt"].iloc[0])
    fig, ax = plt.subplots(figsize=(9, 4.4))
    farben = [ORANGE if v > 2 * nrw else GRUEN for v in regionen.BEV_je_Ladepunkt]
    balken = ax.barh(regionen.Region, regionen.BEV_je_Ladepunkt, color=farben, height=0.65)
    ax.invert_yaxis()
    for b, v in zip(balken, regionen.BEV_je_Ladepunkt):
        ax.text(v + 0.3, b.get_y() + b.get_height() / 2, de(v, 1), va="center", fontweight="bold", color=DUNKEL, fontsize=11,
                bbox=dict(facecolor="white", edgecolor="none", pad=1), zorder=5)
    ax.axvline(nrw, color=GRAU, ls="--", lw=1.4)
    ax.text(nrw + 0.3, len(regionen) - 0.45, f"NRW gesamt: {de(nrw, 1)}", color=GRAU, fontsize=10, va="bottom")
    ax.grid(axis="x", color="#E3E8E6")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, regionen.BEV_je_Ladepunkt.max() * 1.12)
    ax.set_xlabel("Elektroautos (BEV) je öffentlichem Ladepunkt (niedriger = bessere Versorgung)")
    fig.tight_layout()
    return fig


def seite_empfehlung(bev):
    st.title("Empfehlung: Es kommt auf die Fahrleistung an")
    empfehlungen = [
        ("bis 10.000 km", "Kein Vorteil nachweisbar; Break-even im Median erst bei ≈ 11.000 km"),
        ("ab 15.000 km", "E-Auto meist günstiger – wenn zu Hause geladen wird (≈ 35 ct/kWh)"),
        ("Nur öffentlich laden", "Ab ≈ 44 ct/kWh ist meist der Verbrenner günstiger"),
        ("Aufpreis > 10.000 €", "Wird in 5 Jahren meist nicht zurückverdient – Verbrenner prüfen"),
    ]
    links, rechts = st.columns([3, 2])
    with links:
        for titel, text in empfehlungen:
            with st.container(border=True):
                a, b = st.columns([1, 2])
                a.markdown(f"**{titel}**")
                b.markdown(text)
        st.caption("Gilt für Neuwagen und Preise von Oktober 2026; 5-Jahres-Werte vom ADAC "
                   "(Strom 35 ct/kWh, falls nicht anders genannt), 10 Jahre als Szenario.")
    with rechts:
        with st.container(border=True):
            st.markdown("**Neue Fragen**\n"
                        "- Wie entwickeln sich Restwerte alter E-Autos?\n"
                        "- Wie verändern NRW-Ladepreise das Ergebnis?\n"
                        "- Wo in NRW fehlen öffentliche Ladepunkte?")

    st.subheader("Ausblick: Wo fehlen öffentliche Ladepunkte?")
    regionen = bev[bev.Region != "NRW gesamt"]
    spitze = regionen.loc[regionen.BEV_je_Ladepunkt.idxmax()]
    uebrige = regionen[regionen.Region != spitze.Region].BEV_je_Ladepunkt.median()
    zeige(chart_ladepunkte(bev))
    st.caption(f"{spitze.Region}: {de(spitze.BEV_je_Ladepunkt, 1)} Elektroautos je öffentlichem Ladepunkt – rund "
               f"{de(spitze.BEV_je_Ladepunkt / uebrige, 1)}-mal so viel wie im Median der übrigen Regionen. "
               "BEV-Bestand: KBA 01.01.2026, Ladepunkte: Bundesnetzagentur 01.09.2026; ohne private Ladestationen.")

    with st.expander("Quellen"):
        st.markdown(
            "- ADAC e. V. (2026): Kostenvergleich E-Fahrzeuge, Plug-in-Hybride und Verbrenner, Stand 10.2026\n"
            "- Kraftfahrt-Bundesamt: Verkehr in Kilometern 2024; Bestand FZ1.2 (01.01.2026)\n"
            "- Bundesnetzagentur: Ladesäulenregister (01.09.2026); Destatis: Einwohner (31.12.2025)\n"
            "- ADAC Autokatalog: VW Golf 1.5 TSI, VW ID.3 Neo; ADAC (2026): Inspektionskosten E-Auto vs. Verbrenner\n"
            "- Bundesregierung: Kfz-Steuerbefreiung für E-Autos bis 2035\n"
            "- Schaible, J.: Vorlesungen Datenkompetenz in Unternehmen, TH Köln, WS 2026/27\n"
            "- Eigene Auswertung: Python, pandas, SciPy, Matplotlib, Streamlit")


# --------------------------------------------------------------------------- Navigation
def blaettern(schritt):
    i = SEITEN.index(st.session_state.seite)
    st.session_state.seite = SEITEN[min(max(i + schritt, 0), len(SEITEN) - 1)]


def main():
    st.set_page_config(page_title="E-Auto vs. Verbrenner", page_icon="⚡", layout="wide")
    basis, sens, bev, n_fahrzeuge = laden()

    st.sidebar.markdown("### E-Auto vs. Verbrenner")
    seite = st.sidebar.radio("Navigation", SEITEN, key="seite", label_visibility="collapsed")
    st.sidebar.caption("Datenkompetenz in Unternehmen · WS 2026/27")

    if seite == SEITEN[0]:
        seite_ausgangslage(basis)
    elif seite == SEITEN[1]:
        seite_daten(basis, n_fahrzeuge)
    elif seite == SEITEN[2]:
        seite_ergebnisse(basis)
    elif seite == SEITEN[3]:
        seite_breakeven(basis)
    elif seite == SEITEN[4]:
        seite_strompreis(basis, sens)
    elif seite == SEITEN[5]:
        seite_segmente(basis)
    elif seite == SEITEN[6]:
        seite_robustheit(basis)
    elif seite == SEITEN[7]:
        seite_limitationen()
    elif seite == SEITEN[8]:
        seite_empfehlung(bev)
    else:
        lp.zeige_seite(seite, lp.lade_ladeinfrastruktur())

    st.divider()
    i = SEITEN.index(seite)
    zurueck, _, weiter = st.columns([1, 6, 1])
    zurueck.button("← Zurück", on_click=blaettern, args=(-1,), disabled=i == 0)
    weiter.button("Weiter →", on_click=blaettern, args=(1,), disabled=i == len(SEITEN) - 1)


main()
