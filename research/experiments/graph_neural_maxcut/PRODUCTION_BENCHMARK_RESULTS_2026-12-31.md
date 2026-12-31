# Wyniki benchmarku produkcyjnego VNS/Tabu — 2026-12-31

## Status wykonania

- GitHub Actions run: [52949244966](https://github.com/fufek/hv5-quantum-lab/actions/runs/52949244966) — **success**.
- Wszystkie kroki instalacji, benchmarku i uploadu artefaktu zakończone powodzeniem.
- Artefakt: `hv5-production-neural-hybrid-results`, ID `18323381490`, SHA-256 `f298d441d31e805855de9d599619e3d39a6a326b74219fbeb8bfb575c6db0cde`.
- PyTorch: `2.16.0+cpu`.
- 1 620 rekordów: 3 rozmiary × 3 rodziny × 10 grafów × 3 seedy modelu × 3 inicjalizacje × 2 algorytmy.

## Wynik główny

**Nie ma dowodu, że obecna GNN daje przewagę nad zachłanną inicjalizacją.** Produkcyjne VNS i Tabu poprawiają słabe starty GNN, ale wyniki końcowe są zwykle bardzo zbliżone do greedy, a inferencja GNN dodaje koszt. W rodzinie bipartite zachłanna inicjalizacja od razu osiąga `cut / sum(weights) = 1.0`, więc jest lepsza i tańsza od sieci.

Poniższa tabela pokazuje średnią końcową wartość cięcia podzieloną przez sumę wag krawędzi. To **normalizacja**, nie ratio do optimum.

| n | Rodzina | Algorytm | Random | Greedy | GNN |
|---:|---|---|---:|---:|---:|
| 50 | ER | Tabu | 0.6570 | 0.6563 | 0.6562 |
| 50 | ER | VNS | 0.6540 | 0.6516 | 0.6551 |
| 50 | BA | Tabu | 0.6602 | 0.6600 | 0.6600 |
| 50 | BA | VNS | 0.6585 | 0.6591 | 0.6582 |
| 50 | Bipartite | Tabu/VNS | 1.0000 | 1.0000 | 1.0000 |
| 100 | ER | Tabu | 0.6106 | 0.6111 | 0.6100 |
| 100 | ER | VNS | 0.6077 | 0.6074 | 0.6092 |
| 100 | BA | Tabu | 0.6093 | 0.6102 | 0.6093 |
| 100 | BA | VNS | 0.6079 | 0.6090 | 0.6088 |
| 100 | Bipartite | Tabu/VNS | 1.0000 | 1.0000 | 1.0000 |
| 200 | ER | Tabu | 0.5768 | 0.5773 | 0.5773 |
| 200 | ER | VNS | 0.5756 | 0.5764 | 0.5758 |
| 200 | BA | Tabu | 0.5769 | 0.5778 | 0.5773 |
| 200 | BA | VNS | 0.5767 | 0.5776 | 0.5764 |
| 200 | Bipartite | Tabu/VNS | 1.0000 | 1.0000 | 1.0000 |

## Sparowane różnice GNN minus greedy

Bootstrap 95% CI liczony na 10 seedach grafów; dla każdego grafu najpierw uśredniono trzy seedy modelu. Różnica dotyczy końcowego `cut / sum(weights)`. To analiza eksploracyjna, bez korekty na wielokrotne porównania.

| n | Rodzina | Algorytm | Średnia różnica | 95% CI |
|---:|---|---|---:|---:|
| 50 | ER | VNS | +0.00344 | [+0.00037, +0.00634] |
| 50 | ER | Tabu | -0.00007 | [-0.00460, +0.00357] |
| 50 | BA | VNS | -0.00086 | [-0.00242, +0.00085] |
| 50 | BA | Tabu | -0.00003 | [-0.00075, +0.00073] |
| 100 | ER | VNS | +0.00172 | [+0.00006, +0.00344] |
| 100 | ER | Tabu | -0.00118 | [-0.00213, -0.00043] |
| 100 | BA | VNS | -0.00025 | [-0.00215, +0.00180] |
| 100 | BA | Tabu | -0.00084 | [-0.00245, +0.00084] |
| 200 | ER | VNS | -0.00066 | [-0.00248, +0.00118] |
| 200 | ER | Tabu | -0.00001 | [-0.00131, +0.00131] |
| 200 | BA | VNS | -0.00124 | [-0.00209, -0.00029] |
| 200 | BA | Tabu | -0.00043 | [-0.00189, +0.00085] |

Bipartite pominięto w tabeli różnic, ponieważ wszystkie warianty kończą z wynikiem 1.0 i różnica jest dokładnie zerowa.

## Ważne obserwacje

1. **GNN ma słabą jakość startową na większych grafach.** Średnie początkowe `cut / sum(weights)` dla GNN wynosi około 0.16–0.54 zależnie od rodziny i rozmiaru, zwykle wyraźnie poniżej greedy (około 0.56–0.62 dla ER/BA). Algorytmy lokalnego przeszukiwania naprawiają ten słaby start.
2. **Brak przewagi konsekwentnej.** GNN+VNS wygrywa z greedy w dwóch komórkach ER (n=50 i n=100), ale przegrywa w BA n=50 i n=200. Dla Tabu GNN jest słabsze w ER n=100 i BA n=100/200.
3. **Koszt inferencji.** GNN dodaje czas do wariantu GNN; w tym przebiegu jest to zwykle niewielki, ale dodatni narzut. Nie widać stabilnego przyspieszenia całkowitego czasu.
4. **Bipartite nie jest wymagającym testem dla greedy.** Greedy od razu osiąga górną granicę `sum(weights)`; rodzina ta nie rozróżnia jakości lokalnych metod.
5. **Brak optimum dla n=50–200.** Nie wolno interpretować wartości w tabeli jako procentu optimum ani twierdzić, że osiągnięto optymalność dla ER/BA.

## Ograniczenia i kontrola jakości

- 10 różnych grafów na komórkę to mała próba; bootstrap jest orientacyjny.
- Każdy punkt czasowy jest pojedynczym pomiarem ściennym; mikrosekundowe różnice są podatne na szum CI/CPU.
- GNN trenowano na małych grafach n=12, a testowano n=50–200. To celowy test transferu rozmiaru, ale też silna zmiana rozkładu.
- Budżety VNS i Tabu są stałe w liczbie iteracji/kroków, nie w czasie.
- Grafy są syntetyczne. Nie użyto archiwalnych benchmarków HV5, bo ich proweniencja/porównywalność wymaga osobnego audytu.
- Wszystkie wywołania algorytmów pochodzą z produkcyjnego `hv5.algorithms`; adaptery pilotażowe nie są używane.

## Rekomendowany następny eksperyment

Nie zwiększać jeszcze skali treningu GNN bez diagnozy. Najpierw:
1. Zmierzyć rozkład logitów i udział wierzchołków przypisanych do obu stron; sprawdzić, czy sieć nie zapada się do prawie stałej partycji.
2. Trenować na rozmiarach zbliżonych do testowych albo użyć treningu wieloskalowego i cech niezależnych od skali.
3. Dodać prosty postprocessing GNN (komplement/odwrócenie, lokalne dopracowanie) i porównać koszt z greedy.
4. Zwiększyć liczbę instancji do co najmniej 30–50 seedów oraz wykonać powtórzone pomiary czasu.
5. Dla ER/BA dodać mocniejsze testy i porównanie time-to-target; dla bipartite raportować osobno, bo greedy już zna rozwiązanie przez konstrukcję.

**Decyzja badawcza:** obecny GNN nie powinien być domyślną inicjalizacją produkcyjną. Zachować jako gałąź badawczą; kolejne prace skupić na poprawie transferu i jakości samej partycji startowej.
