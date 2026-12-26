# 貓糧資料

- `raw/momo_YYYY-MM-DD.txt`：momo 搜尋（依月銷量）盤點快照，每行 `i_code|dry/wet|排名|售價|品名`。
- `raw/momo_YYYY-MM-DD.json`：同上，加上品牌、總重、每公斤單價、處方標記（`scripts/inv.py` 產生）。
- `products_master_draft.json`：依品牌＋系列歸併的產品線草稿（`scripts/master.py` 產生），尚未人工確認。
- `ingredients/`：逐口味的成分、營養分析與熱量，每筆附來源網址與查證日期。
- `changes/YYYY-MM-DD.md`：每週價格與上下架變動摘要。

## 資料結構
產品線（品牌＋系列）→ 口味／配方（成分、營養、熱量、主要蛋白來源）→ 規格（重量、包數、價格）。
成分與熱量記在口味層；價格記在規格層。同系列其他口味的資料不互相頂替，除非品牌官方註明全系列同一配方。

## 成分查證順序
1. momo 商品頁（文字或規格圖）
2. 品牌官網
3. 其他電商（PChome、蝦皮商城、寵物通路等）
4. Google 圖片搜尋包裝實品圖（營養分析與成分表要清楚可讀）

四個來源都查不到完整標示 → `status: "unverified"`，網站顯示「成分以商品頁為準」標籤，不參與營養排名。

## 網站價格（每週更新）
網站只顯示「最新快照往前 14 天內，在 momo 實際看到的售價」。每週抓完快照、跑完 `scripts/inv.py` 後執行：

    python3 scripts/update_prices.py

- 只改 `public/index.html` 的 PRICE 區塊，不新增品項、不碰成分。
- `site_map.json`：網站品項 id → momo i_code。名稱相同的新賣場會自動加入；比對不到的手動補。
- 兩週內看不到售價的規格不顯示；整款都看不到，網站標「近兩週 momo 沒有售價」且不列入推薦。
- 與過去 90 天的中位數相差 10% 以上，標「便宜／貴 X%」（只有一份舊快照時，直接跟那天比）。
- 快照筆數不到前次的六成時，程式會停下來、不更新網站。

## 多口味的呈現（網站）
- 同一款（同一個網站品項 id）只有一張卡片，卡片會寫「另有 A、B 口味；此處營養成分以「X」口味呈現」。
- X 取 momo 商品頁選項的第一個（預設）；該口味還沒有成分時，依序取下一個有成分的口味。
- `flavors.json`：品項 id → `{src, date, options, others, unit, complete}`。`options` 依 momo 選項順序，名稱要和 `ingredients/` 的 `flavor` 完全相同才對得上。
  - `src`: `momo`（實際讀到選項）／`title`（momo 品名列出的順序）／`channel`（只從其他通路知道有哪些口味，順序未知）。
- 只有 `src: "momo"` 且第一個選項有成分時，網站才會寫「momo 預設選項」。
- 改完 `flavors.json` 或 `ingredients/` 後，要重跑：`node scripts/export_site.js /tmp/site.json && python3 scripts/merge_nut.py /tmp/site.json`。
- 每週排程新查到的成分先標 `"review": "pending"`，合併時會略過；確認後拿掉這個欄位再重跑。
