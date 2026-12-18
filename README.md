# E-Auto oder Verbrenner: Was lohnt sich wirklich?

Streamlit-Präsentation zum Projekt (Datenkompetenz in Unternehmen, TH Köln).

## Starten

```
pip install -r requirements.txt
streamlit run app.py
```

Navigation: Seitenleiste links oder die Knöpfe „← Zurück" / „Weiter →" unten.

## Seiten

1. Ausgangslage – Leitfrage, H₀/H₁
2. Daten & Methode – Pipeline, Paarregel, Beispiel Golf/ID.3, alle 54 Paare
3. Ergebnisse – Regler für Fahrleistung, Strompreis, Benziner/Diesel, Segmente
4. Break-even – je Paar wählbar, Verteilung über alle Paare
5. Strompreis – ab wann kippt der Vorteil
6. Segmente – Boxplots je Segment und Strompreis
7. Robustheit & Langzeit
8. Limitationen & Bias-Reflexion
9. Empfehlung & Ausblick (Ladeinfrastruktur NRW)

Teil Ladeinfrastruktur (9 Regionen in NRW):

10. Ladeinfrastruktur: Frage & Daten – Leitfrage, H₀/H₁, Kennzahlen
11. Ladeabdeckung – Einwohner je Ladepunkt, Schnellladeanteil, je Region wählbar
12. E-Autos je Ladepunkt – Boxplot, Ausreißer Kreis Euskirchen
13. Zusammenhang & Hypothese – Streudiagramm, Pearson/Spearman, Euskirchen ein-/ausschalten
14. Ladegeschwindigkeit – Ladeleistung je Ladepunkt, Mittelwert vs. Median, Load-Sharing, Datenqualität
15. Fazit Ladeinfrastruktur

## Dateien

| Datei | Inhalt |
|---|---|
| `app.py` | Oberfläche (Streamlit) und Diagramme (Matplotlib) |
| `auswertung.py` | Rechnung: Gesamtkosten, t-Test, Wilcoxon, Konfidenzintervall, Break-even, Strompreis-Kipppunkt |
| `paare_liste.py` | Die 54 Modellpaare (aus `paare.py`) |
| `daten/fahrzeuge_35ct.csv`, `_45ct`, `_60ct` | ADAC-Kosten je Strompreis (583 Fahrzeuge) |
| `daten/bev_je_ladepunkt_nrw.csv` | BEV je öffentlichem Ladepunkt, 9 Regionen + NRW |
| `ladepunkte.py` | Seiten 10–15 (Ladeinfrastruktur) |
| `daten/ladeinfrastruktur_nrw.csv` | Ladepunkte, Einwohner, BEV, Schnellladeanteil, Ladeleistung, Load-Sharing; 9 Regionen + NRW (BNetzA 01.09.2026, KBA 01.01.2026, Destatis 31.12.2025) |

## Rechnung

- Gesamtkosten 5 Jahre = ct/km × km pro Jahr × 5 / 100
- Differenz = E-Auto − Verbrenner (negativ = E-Auto günstiger)
- Test: gepaarter t-Test, einseitig, α = 5 %, zusätzlich Wilcoxon
- Strompreis: ADAC liefert 35 / 45 / 60 ct/kWh, dazwischen wird linear interpoliert (nur die E-Auto-Kosten ändern sich)

## Hinweis

Auf Folie 10 (Robustheit) und Folie 12 (Langzeit) stehen feste Werte aus separaten Rechnungen.
Sie sind auf Seite 7 der App als Zahlen hinterlegt, nicht live berechnet.
