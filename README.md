# 吉他 / 貝斯指板圖產生器

用 Python + Pillow 產生吉他、貝斯指板圖（PNG 或 JPG），音符可標成音名（C D E F G A B）或簡譜（1–7，首調唱名）。

## 安裝

```bash
pip install -r requirements.txt   # 只需要 Pillow
```

## 用法

```bash
python fretboard.py -o out.png                                   # 吉他、C 大調、音名
python fretboard.py -l jianpu -k G -o g_jianpu.png               # 簡譜，1 = G
python fretboard.py -i bass4 -l jianpu -k E --show-all -o b.png  # 4 弦貝斯，調外音以空心圓顯示
python fretboard.py -s all -f 15 -o all.jpg                      # 全部 12 個音、15 格、輸出 JPG
python fretboard.py -t "D2 A2 D3 G3 B3 E4" -k D -o dropd.png     # 自訂調弦
```

輸出格式由副檔名決定（`.png` / `.jpg`）。

## 範例

以下圖片都在 [`samples/`](samples/)，用對應的指令產生。

### 吉他 C 大調，音名，主音標紅

```bash
python fretboard.py -o samples/guitar_C_major_notes.png --highlight-root
```

![guitar C major notes](samples/guitar_C_major_notes.png)

### 吉他 G 大調，簡譜（1 = G）

```bash
python fretboard.py -o samples/guitar_G_major_jianpu.png -l jianpu -k G
```

![guitar G major jianpu](samples/guitar_G_major_jianpu.png)

### 吉他全部 12 個音，15 格，輸出 JPG

```bash
python fretboard.py -o samples/guitar_all_notes_15fret.jpg -s all -f 15
```

![guitar all notes 15 frets](samples/guitar_all_notes_15fret.jpg)

### 吉他 A 小調五聲音階，深色主題

```bash
python fretboard.py -o samples/guitar_A_minor_pentatonic_dark.png -s pentatonic-minor -k A -f 15 --highlight-root --theme dark
```

![guitar A minor pentatonic dark](samples/guitar_A_minor_pentatonic_dark.png)

### 吉他 Drop D 調弦，F 大調簡譜，自訂標題

```bash
python fretboard.py -o samples/guitar_dropD_F_major_jianpu.png -l jianpu -k F -t "D2 A2 D3 G3 B3 E4" --title "Drop D | F major | 1 = F"
```

![guitar drop D F major jianpu](samples/guitar_dropD_F_major_jianpu.png)

### 4 弦貝斯 C 大調，音名

```bash
python fretboard.py -o samples/bass4_C_major_notes.png -i bass4 -k C -s major --highlight-root
```

![bass4 C major notes](samples/bass4_C_major_notes.png)

### 4 弦貝斯 E 大調簡譜，調外音以空心圓顯示

```bash
python fretboard.py -o samples/bass4_E_major_jianpu_showall.png -i bass4 -l jianpu -k E --show-all
```

![bass4 E major jianpu show all](samples/bass4_E_major_jianpu_showall.png)

### 4 弦貝斯 C 大調，21 格，主音標紅

用 `-f` 指定要畫到第幾格（1–36）。

```bash
python fretboard.py -o samples/bass4_C_major_21fret.png -i bass4 -k C -s major -f 21 --highlight-root
```

![bass4 C major 21 frets](samples/bass4_C_major_21fret.png)

### 5 弦貝斯全部音，24 格，真實琴格比例

```bash
python fretboard.py -o samples/bass5_all_notes_24fret_real.png -i bass5 -s all -f 24 --spacing real
```

![bass5 all notes 24 frets real spacing](samples/bass5_all_notes_24fret_real.png)

### 6 弦貝斯 C 大調，音名

```bash
python fretboard.py -o samples/bass6_C_major_notes.png -i bass6 -k C -s major --highlight-root
```

![bass6 C major notes](samples/bass6_C_major_notes.png)

### 4 弦貝斯和弦組成音：C、Cmaj7、C7、Cm、Cm7（只畫必要的琴格）

用 `-c` 指定和弦，圖上只顯示和弦組成音，根音標紅；`--start-fret 2 -f 5` 只畫第 2–5 格（不畫空弦和第 1 格）。Cm、Cm7 第 2 格沒有和弦音，所以畫第 3–6 格，包含 A 弦第 6 格的 Eb。`--color-by octave` 讓同一個八度的音用同一個顏色（從根音往上算一個八度，例如 C2–B2），根音加黑框。加 `--legend` 可在圖下方顯示顏色對照（例如 C2–B2）。`--with-scale` 會把和弦所屬的大調或小調音階其他音用白底點標在琴格上（小和弦用自然小調，其他用大調；也可指定，例如 `--with-scale mixolydian`）。`-l jianpu` 用數字取代音名，以和弦根音為 1，例如 Cm 寫成 1 b3 5。

```bash
python fretboard.py -i bass4 -c C --start-fret 2 -f 5 --color-by octave --with-scale -l jianpu -o samples/bass4_C_chord_2-5.png
python fretboard.py -i bass4 -c Cm --start-fret 3 -f 6 --color-by octave --with-scale -l jianpu -o samples/bass4_Cm_chord_3-6.png
python fretboard.py -i bass4 -c Cmaj7 --start-fret 2 -f 5 --color-by octave --with-scale -l jianpu -o samples/bass4_Cmaj7_chord_2-5.png
python fretboard.py -i bass4 -c C7 --start-fret 2 -f 5 --color-by octave --with-scale -l jianpu -o samples/bass4_C7_chord_2-5.png
python fretboard.py -i bass4 -c Cm7 --start-fret 3 -f 6 --color-by octave --with-scale -l jianpu -o samples/bass4_Cm7_chord_3-6.png
```

合成一張，上排是大三和弦系（C、Cmaj7、C7），下排是小三和弦系（Cm、Cm7）（[`samples/bass4_C_chords_all.png`](samples/bass4_C_chords_all.png)）：

![C, Cmaj7, C7, Cm, Cm7 chords on 4-string bass](samples/bass4_C_chords_all.png)

想看其他把位，用 `--start-fret` 裁切指板，例如第 7–11 格、簡譜（和弦音會顯示成 1 b3 5 b7）：

```bash
python fretboard.py -c Cm7 --start-fret 7 -f 11 -l jianpu -o cm7_7-11.png
```

## 參數

| 參數 | 說明 |
|---|---|
| `-i, --instrument` | `guitar`（預設）、`guitar7`、`bass4`、`bass5`、`bass6`、`ukulele` |
| `-t, --tuning` | 自訂調弦，由低音弦到高音弦，例如 `"D2 A2 D3 G3 B3 E4"` |
| `-f, --frets` | 格數，1–36（預設 12） |
| `-l, --labels` | `note` 音名、`jianpu` 簡譜、`octave` 含八度（C4） |
| `-k, --key` | 調性 / 主音；簡譜時就是「1」的音（預設 C） |
| `-s, --scale` | `major`（預設）、`minor`、`harmonic-minor`、`melodic-minor`、`pentatonic-major`、`pentatonic-minor`、`blues`、`dorian`、`mixolydian`、`all` |
| `-c, --chord` | 只顯示和弦組成音（會取代 `-k` / `-s`），例如 `C`、`Cm`、`Cmaj7`、`C7`、`Cm7`、`Cdim`、`Csus4`、`Cadd9`、`F#m7b5` |
| `--start-fret` | 從第幾格開始畫（預設 0 = 含空弦與琴枕）；和 `-f` 一起用來裁切指板，例如 `--start-fret 5 -f 8` |
| `--show-all` | 調外音也畫出來（空心圓） |
| `--accidental` | `sharp` / `flat` / `auto`；簡譜 auto 會用 #4、b3、b6、b7 這類常見寫法 |
| `--highlight-root` | 音名模式也把主音標紅（簡譜模式一律標紅 1） |
| `--spacing` | `equal` 等寬格（預設）或 `real` 真實琴格比例 |
| `--color-by` | `degree`（預設，根音紅、其他藍）或 `octave`（同一個八度同色，從根音算起；根音加黑框） |
| `--with-scale` | 搭配 `-c`，把音階其他音用白底點標出；不給值時小和弦用 `minor`、其他用 `major`，也可指定任一 `-s` 音階 |
| `--legend` | 搭配 `--color-by octave`，在圖下方加八度顏色對照 |
| `--theme` | `light` / `dark` |
| `--lefty` | 左手琴鏡像 |
| `--zoom` | 圖片放大倍率（預設 2） |
| `--title` | 自訂標題；`--title ""` 不顯示標題 |

## 說明

- 圖的方向：琴枕在左，最低音弦在最下面（與 TAB 譜一致）；最左邊一欄是空弦音。
- 簡譜採首調：`-k` 指定的音就是 1。小調用 `-s minor` 時會顯示為 1 2 b3 4 5 b6 b7；若習慣「小調以 6 為主音」的寫法，改用關係大調，例如 A 小調用 `-k C`。
- 圖片內文字只用英數字，避免各系統缺少中文字型。字型會自動找 DejaVu / Arial，找不到時用 Pillow 內建字型。
