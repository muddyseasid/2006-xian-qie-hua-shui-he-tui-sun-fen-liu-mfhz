SPEC = {'code': '2006', 'name': '鲜切花水合退损分流', 'staff': '鲜花分拨质控员', 'ticket': '到货花箱', 'zones': ['昆明批', '临沂批', '斗南批'], 'features': ['箱温', '离水小时', '花杆硬度', '花头碰伤'], 'target': '退损风险', 'unit': '概率', 'algorithm': '深度受限分类树', 'screen': '花盒陈列', 'problems': ['高温脱水和机械挤压需要不同处理渠道', '同产地连续占满水合位时保留其他产地抽检席位'], 'ranges': ((0, 32), (0, 30), (1, 9), (0, 20)), 'derived': ['箱温离水积', '压花僵直'], 'kind': 'probability', 'limit': 0.34, 'capacity': 12, 'quantile': None,
        # 现场测点允许的测量误差带（原始单位）：箱温 ±0.5℃，离水时长 ±0.5 小时
        'tolerance': {'箱温': 0.5, '离水小时': 0.5},
        'rescue_route': '压伤取证后限时水合',
        'reserve_last_seat': True}
