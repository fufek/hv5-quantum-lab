# Eksperymentalna GNN dla MAX-CUT

## Cel
Pierwszy test sieci message-passing na grafach HV5. Nie jest to zastępstwo dla VNS/Tabu ani dowód przewagi sieci.

## Metoda
- 12 wierzchołków, wagi 1–10, parametr p=0,4.
- Rodziny: Erdős–Rényi, Barabási–Albert i bipartite, zgodnie z generatorami HV5.
- 16 grafów treningowych i 10 testowych na rodzinę; seedy grafów odpowiednio 0–15 i 100–109.
- 3 niezależne inicjalizacje modelu: 7, 13, 29; 30 epok, Adam, learning rate 0,01.
- Dwie warstwy message-passing, 16 cech ukrytych, wejście: ważony stopień i losowa cecha węzła.
- Etykiety: dokładny MAX-CUT przez enumerację z ustalonym pierwszym bitem. Funkcja straty symetryczna względem komplementu partycji.
- Porównanie: pojedyncza losowa partycja i zachłanna partycja sekwencyjna. Metryka: wartość cięcia / dokładne optimum.

## Wyniki pilotażowe (średnia z 3 seedów modelu)
| Rodzina | GNN | Losowa | Zachłanna |
|---|---:|---:|---:|
| Erdős–Rényi | 0,5858 | 0,5856 | 0,9272 |
| Barabási–Albert | 0,7658 | 0,5449 | 0,9131 |
| Bipartite | 0,5580 | 0,5091 | 1,0000 |

Model nie pokonał zachłannego baseline'u w żadnej rodzinie. Na ER był praktycznie równy losowej partycji. To wynik negatywny, ale użyteczny: sama lokalna agregacja i nadzorowane etykiety nie wystarczyły w tej konfiguracji.

## Pochodzenie i ograniczenia
Wyniki uzyskano lokalnie na CPU (PyTorch 2.10.0+cpu). Ponieważ środowisko wykonawcze nie miało dostępu do checkoutu GitHub, lokalny przebieg używał tymczasowej, ręcznie odtworzonej implementacji generatorów i funkcji celu HV5; kod eksperymentu w repo importuje bezpośrednio `hv5.graph`. Nie jest to zatem niezależnie zweryfikowany wynik z checkoutu repozytorium. Nie użyto archiwalnych instancji BA n=30 ani wyników equal-time n=22. Nie porównano czasu ani VNS/Tabu. Test jest mały, a dokładne etykiety nie skalują się na duże grafy.

## Odtworzenie
Z katalogu głównego repozytorium:
```bash
python -m pip install torch
python research/experiments/graph_neural_maxcut/run.py --output /tmp/gnn-results.json
```

## Dalszy rozwój
1. Powtórzyć na czystym checkoutu z zapisaniem pełnego JSON i wersji środowiska.
2. Dodać VNS/Tabu i equal-time evaluation, nie tylko porównanie jakości.
3. Sprawdzić uczenie bez nadzoru przez różniczkowalną wartość cięcia, wiele restartów i lokalne dopracowanie.
4. Przetestować większe grafy i rzeczywiste zarchiwizowane instancje po potwierdzeniu ich pochodzenia.
