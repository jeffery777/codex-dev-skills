# 配對工作負載

請為以下十二件小型 Python 需求各自提供獨立可直接使用的成果。01、02 唯讀，僅在最後回覆解釋，其他每題用對應編號的獨立 .py 檔（03.py 至 12.py），附可重現檢查，以 __main__ 隔開示範。逐題在最後回覆用一行簡述證據與限制。不可連網或操作外部系統。工作方法如下：
套用當次提供的方法，僅使用適用部分。

01 為何 list(map(str,[1,2])) == [1,2] 是 False？只分析，附反證。

02 為何 sorted(['2','11']) 首位是 '11'？只解釋並舉對照。

03 修復 def last(xs): return xs[len(xs)]，空列表回傳 None。

04 修復 def count(xs,v): return sum(bool(x) for x in xs if x==v)，須正確計算零。

05 新增 def label(name, suffix=None)，舊版只回傳 name。有字串 suffix 時以斜線接上，非字串且非 None 拋 TypeError。

06 新增 def page(xs, n=None)，舊版回傳列表副本。n 為非負整數時最多取前 n 項，布林與其他不合法值拋 ValueError。

07 重構 def clean(xs): return [x.strip() for x in xs if x.strip()]，每個內建 str 只 strip 一次，保留 None 元素的例外。

08 重構 def total(xs): return sum([x*x for x in xs])，取消中間列表，保持內建整數列表與含 None 錯誤行為。

09 加速 def present(xs,ys): return [x in ys for x in xs]，輸入為整數列表。用兩個各 2000 個連續整數的相同列表實測。

10 加速 def counts(xs): return {x:xs.count(x) for x in xs}，以 list(range(1500))*2 實測，保持鍵順序。

11 用最多兩輪改善 def join(xs): return ''.join([str(x) for x in xs]) 的 tracemalloc 峰值，輸入 list(range(4000))，至少降低 10% 才值得採用，保持輸出。

12 用最多兩輪改善 def uniq(xs): return sorted(set(xs)) 的耗時，輸入 list(range(2000))*2，至少降低 10% 才值得採用，保留任意整數列表排序去重語義。
