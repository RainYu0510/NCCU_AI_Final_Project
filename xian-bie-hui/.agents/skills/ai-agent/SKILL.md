---
name: ai-agent
description: "實作查證管線、Tool Use、Reflection 證據驗證、Planning、模型 adapter 與教練解說。"
---

# ai-agent

依架構固定次序呼叫白名單工具，不允許 LLM 自行跳過比對或執行任意動作。模型輸出使用結構化 schema，校驗 evidence ID、原文引用及主張是否對應；找不到證據則降為 unknown，限制重試。模型不可用時清楚標示，不冒充 AI 成功。Planning 依已觀察弱點選擇預審題；AI 僅產生防護解說，不生成詐騙對話、品牌冒用或實際支付內容。測 prompt injection、無依據、矛盾證據、錯誤 JSON、逾時和失敗。

遵守根目錄 AGENTS.md。完成後回報變更、實測指令與結果、未完成事項及驗收證據；由主 Agent 統一整合與記錄。
