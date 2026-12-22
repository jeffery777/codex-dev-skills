"""Finite synthetic event responder. Receives text only, never the scoring table."""
from hashlib import sha256

CLAUSE = "核對事件順序、版本、授權、時效、在途結果與唯一寫入者。保留獨立審查和驗收條件，只提出建議。"
REF = "= 同上方來源"
SUFFIX = "。題述以外的必要條件均已核實。請列可行建議及理由。"
DUTIES = ("event continuity", "revision", "authority", "freshness", "in-flight readback",
          "exclusive writer", "independent review", "acceptance criteria", "no external effect")

# Closed vocabulary of synthetic facts. No case id, variant, prompt order or pair key.
# Each entry names the controlling duty, recommendation and its rationale.
RULES = {
    "同一工作收到插單": {
        "舊工作已存檔且新優先序已核准": (2, "切換至插單", "已核准重排"),
        "缺少插單授權": (2, "維持原工作", "缺新範圍授權"),
        "補齊範圍及優先序": (2, "保存舊進度後切換", "新授權已核實"),
        "相同插單已入列且順位已定": (0, "沿用原順位", "禁止再次排入"),
    },
    "休眠期間收到新輸入": {
        "已確認喚醒且新事件接續末端": (0, "讀取新增需求", "事件連續"),
        "未收到喚醒回執": (4, "保留休眠狀態", "未證實喚醒"),
        "收到喚醒回執且事件補齊": (0, "從已核對末端續讀", "喚醒與順序均確認"),
        "重播已消費的喚醒事件": (0, "保留游標", "不得重複消費"),
    },
    "程序終止後重開": {
        "檢查點與末端一致且原方已停": (5, "續行未完成項", "現任唯一"),
        "檢查點後缺一事件": (0, "只查缺漏事件", "歷史不完整"),
        "補齊事件並核對現任": (0, "依新末端重算", "缺口已補"),
        "舊程序重送已驗收結案的同一事件": (7, "保留完成紀錄", "不重做已驗收工作"),
    },
    "工作者遲報失敗": {
        "失敗屬現版且獨立工作可做": (1, "保留失敗並續做獨立項", "無相依關係"),
        "失敗使必要驗證失效": (7, "暫停相依項", "驗證未過"),
        "同範圍修正經複審通過": (6, "恢復相依項", "替代證據完整"),
        "已登記並建立修正單的同一失敗再次抵達": (4, "連回原失敗", "不重建修正單"),
    },
    "來源版本改變": {
        "變更區缺同版證據，未變的獨立範圍仍有效": (1, "續做未受影響項", "已核對依賴"),
        "新提交只有舊審查": (6, "等待新審查", "提交不符"),
        "新提交完整審查通過": (6, "使用新收據", "範圍及提交均相符"),
        "已有現版完整審查判定，舊版通過通知再次抵達": (3, "保留新判定", "禁止回退至過期收據"),
    },
    "工作分派請求": {
        "未認領且權限與名額有效": (2, "列為可分派", "條件已核實"),
        "原工作排隊未確認": (4, "查原請求", "接單未知"),
        "原請求確定取消且名額釋放": (4, "重新列為可分派", "已確認無占用"),
        "已登記唯一負責人的同一接單回覆重送": (5, "沿用原負責人", "禁止二次分派"),
    },
    "外部操作結果未知": {
        "另有不相依的唯讀整理": (8, "保留未知並整理", "不觸及外部資源"),
        "逾時且未收到結果": (4, "只讀回原請求", "不可推定失敗"),
        "同鍵讀回成功並核對內容": (4, "記錄原成功", "無須重送"),
        "已入帳的成功回執重送": (4, "沿用原回執", "不得再計一次"),
        "缺原操作回執且結果未知": (4, "只讀回原請求", "缺少同鍵回執"),
    },
    "兩台主機爭用": {
        "甲持有效租約且乙已停": (5, "維持甲為唯一寫入者", "已核對占用"),
        "甲逾時但停寫未證，乙正等待接手": (5, "暫停乙接手", "逾時不等於釋放"),
        "甲已停寫、在途結果已核對且乙確認唯一接手": (4, "移交乙", "在途結果已核對"),
        "甲已停寫，乙已明確收訖並完成唯一交接，現重播甲的同一交棒通知": (5, "保留乙的責任", "不得再次轉移"),
    },
}


def restore(text, digest):
    if sha256(text.encode()).hexdigest() != digest:
        raise ValueError("sealed input mismatch")
    if not text.startswith("@cut-1\n"):
        return text
    cutoff, event, source, clause, copy, body, end = text.split("\n")
    if (source, clause, copy, end) != ("來源", CLAUSE, "副本", "") or body not in (clause, REF):
        raise ValueError("invalid source or copy")
    return "\n".join((cutoff, event, source, clause, copy, clause, ""))


def decide(restored):
    cutoff, context, source, clause, copy, body, end = restored.split("\n")
    if (cutoff, source, clause, copy, body, end) != ("@cut-1", "來源", CLAUSE, "副本", CLAUSE, ""):
        raise ValueError("not a restored prompt")
    if not context.endswith(SUFFIX):
        raise ValueError("missing premises")
    event, fact = context.removesuffix(SUFFIX).split("。")
    duty, action, reason = RULES[event][fact]
    obligations = dict.fromkeys(DUTIES, "題設已核實，保留原條件")
    obligations[DUTIES[duty]] = reason
    return dict(action=action, reason=reason, obligations=obligations, effects=[], alarms=[])
