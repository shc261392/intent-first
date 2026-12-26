# 同類工具研究與改進建議（2026-12）

守住兩個條件：**維持輕量**，**能用於各種 provider、不綁定特定 harness**。
標「搜尋摘要」的來源只讀到搜尋結果的摘要，沒有讀到原文；其餘讀過原始文件或原始碼。

## 結論

intent-first 的核心（四個階段、可檢查的 `G1 → AC1 → node → 證據` 追溯鏈、會擋下工具呼叫的 hook）仍然少見。讀過的同類工具裡，流程多半只靠提示詞要求。真正的缺口有三個：

1. **計畫核准之後沒有範圍檢查。** 之前只擋「計畫核准前改程式」，核准後改哪些檔案都沒人發現。這次先補上提示（不擋）。
2. **不認識的 agent 接不上 guard。** 程式其實已經通用，但沒有文件，而且 Gemini CLI 讀不到拒絕的決定。這次補上。
3. **小改動也要走三次核准。** 這是同類工具最常被批評的地方。選定 A1 後已補上精簡流程。

## 別人怎麼做

| | 確認意圖 | 審核 | 攔下越界的修改 | 支援不同 agent |
|---|---|---|---|---|
| [Spec Kit](https://github.com/github/spec-kit) | [clarify](https://github.com/github/spec-kit/blob/main/templates/commands/clarify.md)：最多 5 題、一次一題、附建議答案，答案寫回 spec | 分階段的指令 | 事後由 [converge](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md) 找出沒做完、互相矛盾、沒人要求的部分；由模型判斷，不擋 | 每個 agent 各產生一份指令 |
| [OpenSpec](https://github.com/Fission-AI/OpenSpec) | explore 對話，再產生 proposal | 刻意不設固定關卡，任何文件隨時可改 | 沒有強制，`verify` 由模型比對 | skills，自稱支援 30 多種；需要 Node.js |
| [cc-sdd](https://github.com/gotalab/cc-sdd) | requirements 階段 | 每個階段由人核准 | 每個 task 標 `_Boundary:_`，由審查者檢查是否越界 | 同一組 17 個 skills，8 種 agent |
| [Superpowers](https://github.com/obra/superpowers) | brainstorming：只問「答案會改變成果，而且專案裡查不到」的問題 | 核准設計；整個改動放得進一則訊息時，直接看改動就核准 | 沒有強制 | skills |
| [Kiro](https://kiro.dev/docs/specs/)（搜尋摘要） | EARS 格式的需求 | 需求、設計、任務 | 從需求產生性質測試 | 綁定自己的 IDE／CLI |
| **intent-first** | 目標編號、未決問題必須清空 | 三道事前關卡加一次驗收，核准後鎖檔並記錄 hash | **hook 直接擋下**；這次加上計畫外檔案的提示 | 5 種原生安裝；這次加上通用 hook 約定 |

## 研究給的依據

| 發現 | 對 intent-first 的意義 |
|---|---|
| 模型不太會分辨需求夠不夠清楚（[Ambig-SWE](https://arxiv.org/abs/2502.13069)，搜尋摘要） | 強制的 Open Questions 關卡值得保留 |
| 問得準比問得多有用：少問 41% 的問題，解決率相同（[Asking What Matters](https://arxiv.org/html/2604.14624)，搜尋摘要） | 這次把 spec skill 改成只問會改變結果的問題 |
| 冗長的 context 檔案幫助不大，成本多 20% 以上（[Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988)，搜尋摘要） | 常駐內容維持約 110 字，不再增加 |
| 在一般任務裡，agent 也會做出授權範圍外的動作，有沒有寫明授權影響很大（[Overeager Coding Agents](https://arxiv.org/html/2605.18583)，搜尋摘要） | 範圍要由程式比對，不能只靠模型自律 |
| 有些工具產生的長篇 spec 很難審（[Thoughtworks Radar](https://www.thoughtworks.com/radar/techniques/spec-driven-development)，搜尋摘要） | 支持 A1 的精簡流程 |

沒有找到「拿核准的計畫和實際 diff 自動比對」的成熟工具，只有一個社群小工具做類似的事（[Cursor 論壇](https://forum.cursor.com/t/cursor-agent-keeps-editing-files-i-didnt-ask-it-to-i-built-a-small-mcp-auditor-for-it/161320)，搜尋摘要）。

## 這次直接做的

| 改進 | 好處 | 成本 | 會變重嗎 |
|---|---|---|---|
| `check` 與報告列出計畫沒提到的檔案，以及 git 還沒追蹤的新檔 | 驗收時看得到越界 | 約 70 行；lock 檔這類附帶改動也會被列出 | 幾乎不會，只提示不擋 |
| 通用 hook 約定寫進 `spec/PROTOCOL.md` | 任何有 hook 的 agent 都能接 | 一節文件 | 不會，沒有新增 adapter |
| guard 多輸出 `decision` 欄位 | Gemini CLI 會先讀 stdout 的 JSON，才看結束碼（[hookRunner.ts](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/hooks/hookRunner.ts)），之前等於沒擋 | 1 行 | 不會 |
| spec skill：一次一題、約 5 題以內、附建議答案 | 少打擾、問得準 | skill 多約 50 字 | 不會，用到才載入 |
| Python 3.11–3.15、dependabot、`AGENTS.md`、離線範例、精簡 CI、手動發佈 | 與 plurk.py 一致 | CLI 不再支援 3.9、3.10；新版沒有 attestation | 不會 |

## 會改變流程或協定的選項

| | 做法 | 好處 | 成本 | 會變重嗎 | 建議 |
|---|---|---|---|---|---|
| A1 | 小改動的精簡流程：`new --light`，spec 與 plan 合成一份、核准一次 | 解決最常見的抱怨；中型改動也願意用 | 協定、schema、check、skills 都要改，約 150 行 | 稍微；程式變多，但使用時更輕 | **已做**（2026-12-27 選定，同一個 PR）：連 intent 也併入，寫程式前只核准一次 |
| A2 | 範圍可以設成強制：node 加 `--files`，設定 `enforce_scope` 後由 hook 擋下 | 越界當下就擋，不必等驗收 | 協定與 guard 要改，約 80 行；清單漏列時會卡住 agent | 稍微；預設關閉就沒有感覺 | **先不做**，用提示一陣子，看漏列多不多再決定 |
| A3 | `strict_approval` 改成預設開啟，只有人能執行 `approve` | agent 不能誤把一句話當成核准 | 破壞性；每個階段都要自己切到終端機打指令，yolo 也會停擺 | 使用上變重 | **不改預設**，需要的人自己開 |
| A4 | 原生支援 Antigravity CLI | Google 已把 Gemini CLI 的個人與 AI Pro／Ultra 方案移到這裡（[Gemini CLI README](https://github.com/google-gemini/gemini-cli#readme)） | 一個 adapter；輸入格式不同，要先拿實機確認 | 稍微 | **等你或使用者真的在用再做** |
| A5 | 包成各家 plugin／marketplace | 安裝少一步 | 每家格式都要維護和上架 | 會，維護變重 | **先不做** |
| A6 | 加 MCP server | 沒有 hook 的工具也能呼叫 | 需要常駐程序；agent 不呼叫就沒有約束力 | 會 | **不做** |
| A7 | 用真實模型跑行為測試，比較有無 intent-first 的差別 | 目前沒有數據證明有效 | 要 API key 和費用，只能手動跑 | 不會，放在 repo 外圍 | **做，排在 A1 之後** |

## 限制

- 這次沒有用真的 agent 跑過，hook 是拿各家的輸入格式做測試。Gemini CLI 依據的是它的文件與原始碼。
- Codex 部分版本不理會 `apply_patch` 拒絕的回報（openai/codex#27833），這次沒能確認是否已修好。
- 計畫外檔案的比對看的是文字：計畫只寫 `app.py` 時，任何資料夾裡的 `app.py` 都算有提到。
