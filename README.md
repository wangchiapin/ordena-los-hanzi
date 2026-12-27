# 漢字收納 · Ordena los hanzi

房間裡堆滿了漢字，拿起一個，放進對的箱子。給說西班牙文的中文學習者玩。

網址：https://wangchiapin.github.io/ordena-los-hanzi/

## 玩法
- **聲調**：四個箱子，一聲到四聲。
- **意思分類**：每局隨機抽 3 或 4 類（動物、食物、顏色、昆蟲、身體、大自然、物品）。
- 放錯的字排到旁邊，5 格滿了就結束。

## 檔案
- `index.html`：遊戲本體。詞庫在 `RAW`，每個字的格式是「繁 簡 拼音:西文」，照格式接在後面就能加字。
- `matter.min.js`：重力與碰撞用的程式庫 Matter.js 0.20.0（MIT 授權）。
- `og.jpg`、`icon-*.png`、`apple-touch-icon.png`：分享縮圖與圖示。
- `tests/test_game.py`：自動測試，改完遊戲跑一次，印出 PASS 才算通過。
