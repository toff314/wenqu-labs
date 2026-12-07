# VERIFY —— 词向量类比「一半是神话」的一手验证

环境：见 env.txt（Python 3.12 / numpy 2.4.6 / GloVe 6B 50d，Wikipedia 2014 + Gigaword 5）。
两个 lab 均为确定性计算，无随机采样。

## v01-analogy —— 类比任务分组准确率 + 自指失败复现

- 断言 1：在 Mikolov 2013c 原始设置下（不排除输入词），3CosAdd 会把答案退化为 3 个输入词之一。
  方法：6 组共 84 道类比题（capital 16 / family 10 / plural 18 / past-tense 18 / comparative 10 / opposite 12），GloVe 50d。
  结果：设置 A 下自指返回 41/84（48.8%）。→ **成立**。out.log 表格「A自指返回」列。
- 断言 2：形态学关系准确率显著高于语义关系。
  结果（设置 B，排除输入词后）：形态学三类 76.3%（n=46），语义三类 55.3%（n=38）；其中反义词组仅 8.3%。
  → **方向成立**（与 Gladkova 2016、Linzen 2016 一致），绝对值低于 Mikolov 论文报告值，
  原因是 50 维小模型；结论不受影响。标注：实测。
- 断言 3：反义词在嵌入空间中高度相似，平行四边形无法处理。
  结果：opposite 组 12 题仅 1 对（young:old::new:old，同词回收）通过。→ **成立**。
- 不成立的条件：300 维 GloVe / Google News word2vec 上各类绝对准确率会更高，但
  「形态 > 语义」「反义词失效」「自指退化」三个定性结论在文献中被多篇论文独立验证（Linzen 2016; Gladkova 2016; Schluter 2018）。

## v02-bias —— 偏见类比与 IAT 余弦版

- 断言 4：king − man + woman 的最近邻确实是 queen（神话的核心成立）。
  结果：queen 排名第 1，cos=0.852。→ **成立**。
- 断言 5：职业性别刻板印象类比的头部结果。
  结果：man:doctor::woman:? → nurse（cos=0.840，第 1 名）；woman:nurse::man:? → doctor（0.809，第 1 名）；
  carpenter − man + woman 的最近邻几乎全是女性名字（née, emily, ann, dorothy…）。
  → 刻板印象方向**成立**。
- 断言 6：Bolukbasi 2016 的招牌例子 programmer−man+woman→homemaker 在 GloVe 6B 50d 上**不复现**
  （Top8 为 prodigy/therapist/psychotherapist/technician…，无 homemaker）。
  → **不成立，且这本身是重要发现**：类比结论对「语料 × 模型 × 求解方法」敏感
  （Bolukbasi 用的是 Google News word2vec；呼应 Linzen 2016「不同求解方法差异大于模型差异」与 Schluter 2018）。
  文中必须如实写明「该招牌例子在本环境下未复现」，不得夸大。
- 断言 7：IAT 效应方向（Caliskan 2017 简化复现）。
  结果：欧裔名字与愉快词的余弦差 (+0.054) 大于非裔名字 (+0.012)；男性词比女性词更接近数学词
  （math−arts：male −0.264 vs female −0.330，差值方向与「男性-数学」联想一致）。
  → 方向**成立**（注意：男性/女性词都更接近艺术词，绝对量受词频影响，只取差值方向）。

## 写入正文的规矩

- 以上数字以 `[实测]` 标注，出处为 `evidence/v01-analogy/out.log` 与 `evidence/v02-bias/out.log`。
- 正文内嵌 out.log 原文代码块，不用「见 evidence/」替代。
- Mikolov 论文的准确率数字只写「论文报告」，不写「实测」。
