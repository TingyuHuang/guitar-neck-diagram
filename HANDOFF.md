# 專案交接：吉他 / 貝斯指板圖產生器（guitar-neck-diagram）

> 給 ChatGPT：這份文件是我（Om）之前和另一個 AI 助理合作的專案紀錄。請讀完後接手，之後的回覆請用**繁體中文**。
> 交接日期：2026-12-02

---

## 1. 專案目標

用程式產生吉他、貝斯的**指板圖（PNG / JPG）**，在琴格上標出音名（C D E F G A B）或簡譜數字（1–7，首調）。主要用途是我自己練**四弦貝斯**時看音階和和弦組成音。

## 2. 位置

| 項目 | 位置 |
|---|---|
| GitHub repo | https://github.com/TingyuHuang/guitar-neck-diagram （預設分支 `main`） |
| 本機資料夾 | `/Users/om/Projects/guitar-neck-diagram`（macOS，remote 用 SSH：`git@github.com:TingyuHuang/guitar-neck-diagram.git`） |
| 主程式 | `fretboard.py`（單一檔案，約 500 行） |
| 相依套件 | `requirements.txt`：只有 `Pillow>=10.1` |
| 說明 | `README.md`（繁體中文，含所有範例指令與參數表） |
| 範例圖 | `samples/` |

技術選擇：**Python + Pillow**。選它是因為只需一個套件、跨平台、直接輸出圖檔；不用 matplotlib 或網頁 canvas。

## 3. 目前狀態

- **PR #1「chord-tone diagrams」已合併進 `main`**（merge commit `0e7058c`，2026-12-02）。和弦功能和所有和弦範例圖都在 `main` 上了。
- 本機資料夾目前還停在功能分支 `claude/project-thread-s4rhsj`。要回到最新版：
  ```bash
  cd ~/Projects/guitar-neck-diagram
  git checkout main
  git pull
  git branch -d claude/project-thread-s4rhsj   # 可選，已合併的分支
  ```
- 沒有自動化測試；驗證方式是重跑 README 裡的指令，打開圖片目視檢查。

## 4. `fretboard.py` 用法

```bash
pip install -r requirements.txt
python fretboard.py -o out.png                                   # 吉他、C 大調、音名
python fretboard.py -l jianpu -k G -o g.png                      # 簡譜，1 = G
python fretboard.py -i bass4 -k C -s major --highlight-root -o b.png
python fretboard.py -s all -f 15 -o all.jpg                      # 全部 12 音，15 格，JPG
python fretboard.py -t "D2 A2 D3 G3 B3 E4" -k D -o dropd.png     # 自訂調弦
```

### 參數總表

| 參數 | 說明 |
|---|---|
| `-o, --output` | 輸出檔，副檔名決定 PNG / JPG |
| `-i, --instrument` | `guitar`（預設，E2 A2 D3 G3 B3 E4）、`guitar7`、`bass4`（E1 A1 D2 G2）、`bass5`（B0 E1 A1 D2 G2）、`bass6`（B0 E1 A1 D2 G2 C3）、`ukulele` |
| `-t, --tuning` | 自訂調弦，低音弦到高音弦，要含八度數字 |
| `-f, --frets` | 畫到第幾格，1–36（預設 12） |
| `-l, --labels` | `note` 音名、`jianpu` 簡譜、`octave` 含八度（C4） |
| `-k, --key` | 調 / 主音；簡譜時就是 1 |
| `-s, --scale` | `major`、`minor`、`harmonic-minor`、`melodic-minor`、`pentatonic-major`、`pentatonic-minor`、`blues`、`dorian`、`mixolydian`、`all` |
| `-c, --chord` | 只畫和弦組成音（取代 `-k`/`-s`），支援 `C` `Cm` `C7` `Cmaj7` `Cm7` `Cdim` `Caug` `Csus2/4` `C6` `Cm6` `CmM7` `Cm7b5` `Cdim7` `C7sus4` `Cadd9` `C9` `Cmaj9` `Cm9` 等；音名依和弦拼法（Cm 寫 Eb、C7 寫 Bb） |
| `--start-fret` | 從第幾格開始畫（0 = 含空弦與琴枕）；搭配 `-f` 裁切，如 `--start-fret 2 -f 5` |
| `--show-all` | 調外音也畫（空心圓） |
| `--accidental` | `sharp` / `flat` / `auto` |
| `--highlight-root` | 音名模式也把主音標紅 |
| `--spacing` | `equal`（預設）或 `real` 真實琴格比例 |
| `--color-by` | `degree`（預設：根音紅、其他藍）或 `octave`（同一八度同色，從根音往上算；根音加黑框） |
| `--with-scale [音階]` | 搭配 `-c`，把音階其他音畫成**白底點**；不給值時小和弦用自然小調、其他用大調 |
| `--mark-extensions [樣式]` | 搭配 `-c`，三和弦以外的音（7、9…）用不同樣式：`ring`（預設，空心圈）、`square`、`diamond`、`half`、`dashed`。可一張圖同時表示 C 與 Cmaj7 |
| `--legend` | 搭配 `--color-by octave`，圖下加八度顏色對照（預設不顯示） |
| `--theme` | `light` / `dark` |
| `--lefty` | 左手琴鏡像 |
| `--zoom` | 放大倍率（預設 2） |
| `--title` | 自訂標題，`""` 不顯示 |

### 畫面慣例

- 琴枕在左，**最低音弦在最下面**（與 TAB 譜一致），最左一欄是空弦。
- 圖內文字只用英數字，避免缺中文字型。字型自動找 DejaVu / Arial。
- 指板記號點（3、5、7、9、12…格）用較深的木頭棕色，比較明顯。

### 程式結構（重點）

- 音樂資料：`SHARP_NAMES` / `FLAT_NAMES`、簡譜表 `JIANPU_*`、`SCALES`、`INSTRUMENTS`、`CHORDS`（和弦性質 → 半音距離）。
- `parse_note` / `parse_tuning` / `parse_chord`：解析音名、調弦、和弦名。
- `draw(args)`：用 Pillow 畫整張圖。`default_title(args)`：產生預設標題。`main()`：argparse。
- 加新音階或調弦，只要改 `SCALES` 或 `INSTRUMENTS` 字典；加新和弦性質改 `CHORDS`。

## 5. 和弦組成音圖（PR #1 的內容與決策過程）

最終成品是三張 4 弦貝斯圖，加一張把三張排成一排的合併圖：

| 檔案 | 內容 | 範圍 | 標題 |
|---|---|---|---|
| `samples/bass4_C_Cmaj7_chord_2-5.png` | C 與 Cmaj7 合一張，7 度用空心圈 | 第 2–5 格 | `C / Cmaj7: C E G (B)` |
| `samples/bass4_Cm_Cm7_chord_3-6.png` | Cm 與 Cm7 合一張，b7 用空心圈 | 第 3–6 格 | `Cm / Cm7: C Eb G (Bb)` |
| `samples/bass4_C7_chord_2-5.png` | C7 單獨一張 | 第 2–5 格 | `C7: C E G Bb` |
| `samples/bass4_C_chords_all.png` | 上面三張橫排合併 | | |

產生指令：

```bash
python fretboard.py -i bass4 -c Cmaj7 --start-fret 2 -f 5 --color-by octave --with-scale -l jianpu --mark-extensions -o samples/bass4_C_Cmaj7_chord_2-5.png
python fretboard.py -i bass4 -c Cm7   --start-fret 3 -f 6 --color-by octave --with-scale -l jianpu --mark-extensions -o samples/bass4_Cm_Cm7_chord_3-6.png
python fretboard.py -i bass4 -c C7    --start-fret 2 -f 5 --color-by octave --with-scale -l jianpu -o samples/bass4_C7_chord_2-5.png
```

**注意：** 合併圖 `bass4_C_chords_all.png` 是把三張單圖另外拼起來的，`fretboard.py` 目前**沒有**一次輸出多個和弦的功能。

### 我一路上做的樣式決定（依時間順序）

1. 一開始是吉他版 C、Cm、Cmaj7、C7，空弦到第 5 格 → 我要求**改成四弦貝斯**，吉他版刪掉。
2. Cm 的 Eb 我**偏好 A 弦第 6 格**那個位置（我口語說「第三弦」，指由高往低數的第三條，也就是 A 弦）。
3. **不畫空弦和第 1 格**。C 系列畫第 2–5 格；Cm 第 2 格沒有和弦音，所以**畫第 3–6 格**。
4. 要**合成一張圖**。
5. **同一個八度的音用同一個顏色**（`--color-by octave`）。
6. **不要**八度圖例（C1–B1…），標題**不要**寫「frets x-y」，**不要**寫「bass4」，**不要**「chord tones」字樣。
7. 指板記號點顏色加深。
8. 把和弦所屬的大調 / 小調音階用**白底點**標在琴格上（`--with-scale`）。
9. 琴格上**用數字（簡譜，以根音為 1）取代音名**。
10. Cm 對應 Cm7（性質相近）。然後把**三和弦和七和弦合併**成一張，第四個音（7 度）稍微區分；**C7 比較獨特，單獨保留**。
11. 7 度的標示方式從方形改成**空心圈（ring）**。我看過的候選：菱形、空心圈、半圓、虛線外圈（對照圖在專案檔 `ext_style_options.png`）。
12. 最終：**標題寫音名**，格式 `{和弦}: {音名}`，例如 `C / Cmaj7: C E G (B)`；**琴格上寫數字**。靠顏色、順序、根音黑框、7 度空心圈來對應。

已知小細節：C7 的白底音階用的是 C 大調，所以 B（大調音）和 Bb（C7 的 b7）會同時出現。之前提議可改成 `--with-scale mixolydian`，我還沒決定。

## 6. 我的偏好（請沿用）

- 用**繁體中文**溝通，說明簡短直接。
- 樂器預設**四弦貝斯（bass4，E A D G）**。
- 圖要**精簡**：只畫必要琴格、不要多餘的文字和圖例。
- 標題格式 `{和弦}: {音名}`；琴格上用數字（簡譜，根音 = 1）；同八度同色；音階音用白底點；七度等延伸音用空心圈。
- 小調簡譜預設「1 = 主音」（A 小調寫 1 2 b3…）。
- 改動要更新 README 和 `samples/`，並以 git commit 管理。

## 7. 建議的下一步

1. 本機切回 `main` 並 `git pull`（見第 3 節）。
2. 決定 C7 的白底音階要不要改成 mixolydian（去掉 B、只留 Bb）。
3. 在 `fretboard.py` 加**多和弦合併輸出**，例如 `-c "C/Cmaj7, Cm/Cm7, C7"` 一次輸出排好的合併圖，取代手動拼圖。
4. 加一個**自動選擇琴格範圍**的選項：依和弦音和偏好把位，自動算出最小的 `--start-fret` / `-f`（例如 Cm 自動得到 3–6 格）。
5. 擴充到其他調（F、G、Bb…）和其他和弦（m7b5、dim7、sus4），產生一整套練習圖。
6. 可以加簡單的測試（例如 `parse_chord`、和弦拼法），避免改動後壞掉。

## 8. 給 ChatGPT 的工作方式建議

- 我會把 `fretboard.py` 或 README 的內容貼給你；請直接給出可替換的完整函式或 diff，並附上產生範例圖的指令。
- 你看不到我電腦上的檔案，產生的圖我會自己跑、截圖或描述給你。
- 預設輸出指令以 macOS / zsh 為準。
