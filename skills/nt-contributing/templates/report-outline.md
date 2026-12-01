# Plain-language report outline (stage E)

The one document the author reads before approving. Rendered by
`change-report` in its PR contribution mode (its SKILL.md, 「PR 貢獻模式」),
which takes this outline as the section list. The controller fills every
bracket from the explorer, implementer, reviewer and gate outputs, never from
memory.

Language rules, stricter than the rest of change-report:

- 繁體中文，一句話一個意思，一句不超過二十個字左右。
- 不用術語就不用。非用不可的專有名詞，第一次出現時用一句話說它是什麼，
  之後保留英文原文（cursor、reconciliation、clippy）。
- 每段 code 之後緊接一段白話說明：這段在做什麼、為什麼要看它。
- 數字只放在表格或成績單，不放在句子裡。
- 不寫「顯然」「只要」「簡單來說」。

## 1. 原始問題

- 一句話：使用者看到什麼壞掉。
- 怎麼發現的：真機、測試、還是 issue（附編號）。
- code：出問題的那段，[path:line]，10 到 30 行。
- 白話解釋：這段為什麼會造成上面那個現象。逐步講因果，
  一步一句。

## 2. 本輪決策

- 有哪幾條路：每條一個小標題。
- 每條路：一段 code 草圖（來自 explorer 的 design options），
  加一段白話：它會改變什麼、代價是什麼、誰會受影響。
- 選了哪條、為什麼：一段。指出 codebase 裡的先例（[path]），
  說明為什麼跟先例一樣或不一樣。
- 沒選的路為什麼不選：每條一句。

## 3. 本輪修改

- 改了哪些檔案：表格，檔案、加減行數、一句話說改了什麼。
- 每個重要的改動：before / after 並排的 code，
  加一段白話：改了哪一行、那一行改了以後行為怎麼變。
- 測試：每支新測試一行，說它證明什麼、
  沒有修正時它怎麼失敗（引用實際的失敗訊息）。

## 4. 修改成果

- 成績單：測試 suite、修正前、只加測試、加上修正，三欄數字。
- 檢查：make format、make pre-commit、clippy、相關測試，各一行
  PASS 或 FAIL；FAIL 的寫原因與它是不是環境造成。
- review 結果：stage C 幾個 finding、stage D 幾個 FAIL、各修了幾輪。
- 還沒做的、要作者決定的：每項一句，附它為什麼留著。

## 5. 送出前的清單

- commit：sha、主旨、內文，原樣。
- PR 或 issue：標題與內文的路徑，原樣。
- 上游會發生什麼：push 到 fork 的哪個分支、對上游開什麼、
  對哪個 issue 說 Resolves。
- 作者要做的：批准，或指出要改哪裡。
