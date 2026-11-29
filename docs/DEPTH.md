# AI/ML · 传统 ML 深度登记

## 功能模块

| 模块 | 责任 | 依赖 | 核心文件 | 测试文件 |
| --- | --- | --- | --- | --- |
| M1 | 可追溯收单与修订 | 无 | `src/rose_route/flower_receipts/service.py` | `tests/test_intake.py` |
| M2 | 训练和在线特征投影 | M1 | `src/rose_route/hydration_signals/service.py` | `tests/test_features.py` |
| M3 | 拟合及偏离识别 | M2 | `src/rose_route/reject_tree/service.py` | `tests/test_model.py` |
| M4 | 时间留出与误差估计 | M3 | `src/rose_route/cold_chain_review/service.py` | `tests/test_review.py` |
| M5 | 业务约束及资源安排 | M3 | `src/rose_route/flower_triage/service.py` | `tests/test_planning.py`、`tests/test_rescue_planning.py`、`tests/test_channel_guard.py` |
| M6 | 发布台账及版本回读 | M1 | `src/rose_route/lot_release/service.py` | `tests/test_ledger.py` |

## 深度登记

| 编号 | 现场风险 | 预期 | 核心文件 | 复现测试 |
| --- | --- | --- | --- | --- |
| TRAP-20 | 同号修订冲突 | 最高版本冲突后整单隔离 | `src/rose_route/flower_receipts/service.py` | `tests/test_intake.py::test_conflicting_latest_is_quarantined` |
| TRAP-42 | 未来资料污染训练 | 留出期开始之后确认的实绩无法进入训练 | `src/rose_route/cold_chain_review/service.py` | `tests/test_review.py::test_future_label_cannot_train` |
| TRAP-43 | 空评估分组 | 空留出保留空指标 | `src/rose_route/cold_chain_review/service.py` | `tests/test_review.py::test_empty_holdout_has_no_loss` |
| TRAP-44 | 新作业区高分误放 | 未知区域有显式复核原因 | `src/rose_route/reject_tree/service.py` | `tests/test_model.py::test_new_zone_is_distinct` |
| TRAP-53 | 批量推理受相邻行影响 | 输入顺序影响不了同一单项预测 | `src/rose_route/reject_tree/service.py` | `tests/test_model.py::test_prediction_is_independent` |
| TRAP-54 | 重算读取旧特征快照 | 更改观测数值后特征向量重新投影 | `src/rose_route/hydration_signals/service.py` | `tests/test_features.py::test_changed_readings_are_reflected` |
| TRAP-24 | 资源超账 | 零额度不产生安排量 | `src/rose_route/flower_triage/service.py` | `tests/test_planning.py::test_zero_capacity_cannot_allocate` |
| TRAP-26 | 重试重复签发 | 重复签发返回原凭证 | `src/rose_route/lot_release/service.py` | `tests/test_ledger.py::test_duplicate_issue_keeps_first_receipt` |
| TRAP-61 | 单项试算漏掉联合渠道翻转 | 误差带联合角点重算并标记漏检翻转 | `src/rose_route/flower_triage/channel_guard.py` | `tests/test_channel_guard.py::test_joint_flip_missed_by_single_probe_is_flagged` |
| TRAP-62 | 双伤箱复验与水合互相错过 | 压伤取证后限时水合的抢救渠道 | `src/rose_route/flower_triage/business.py` | `tests/test_rescue_planning.py::test_double_damage_box_uses_evidence_rescue_route` |
| TRAP-63 | 同产地占满最后一席 | 最后一席换给未入席产地 | `src/rose_route/flower_triage/allocation.py` | `tests/test_rescue_planning.py::test_last_seat_is_reserved_for_another_zone` |
| TRAP-64 | 补测后旧预览仍被签发 | 指纹失效拒绝签发，已签凭证按原依据回查 | `src/rose_route/lot_release/service.py` | `tests/test_ledger.py::test_remeasured_preview_fingerprint_is_rejected_but_receipt_stays` |
