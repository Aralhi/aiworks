# Bounty Radar — 开源赏金作战手册

目标:持续扫描 GitHub/Algora 上的开源赏金(bounty),挑出**能赢的**,
完成 → 提 PR → 合并 → 收款。配合每小时进度汇报。

> ⚠️ 现实预期:赏金竞争激烈、周期常为数天,需 PR 被合并 **且** 维护者实际打款才算钱到手。
> 这不是"稳定时薪",而是"持续筛高性价比 + 逐个啃下"。AI 空降火爆赏金(几百条 PR)胜率极低,
> **主战场是刚发布、还没人抢的赏金(FRESH)**。

---

## 0. 为什么需要一个"放开网络"的环境

任务型会话常被锁成 **Trusted 网络 + 单仓库 GitHub 授权**,导致:

| 能力 | Trusted/单仓库会话 | Full + 标准 App 授权会话 |
|---|---|---|
| GitHub 公共搜索 API | ✅ | ✅ |
| 读 Algora 真实金额/竞争度 | ❌(algora.io 不在白名单) | ✅ |
| `git clone` 任意公开仓库 | ❌ | ✅ |
| fork + push + 提 PR 到外部仓库 | ❌ | ✅ |

所以**全自动必须在放开的环境里跑**。

## 1. 一次性环境配置(网页端)

1. 左下角 **云图标 → 新建/编辑 environment**
2. **Network access = `Full`**(或 `Custom`,把 `algora.io`、`*.algora.io` 加进白名单,并勾选保留默认包管理器域名)
3. **GitHub 用标准 App 授权**连接(网页 onboarding),**不要**用"只授权单仓库"的任务模式
   - 文档原话:标准连接下,会话可访问该账号能看到的**任何**仓库
4. 备好收款:**Algora 账号**(用 GitHub `Aralhi` 登录)+ **Stripe 收款方式**

## 2. 跑雷达

```bash
# GitHub-only(Trusted 网络下也能跑,但只看得到标题里写了 [$xxx] 的赏金)
python3 bounty-radar/radar.py

# 想要更高的 API 限额
GITHUB_TOKEN=ghp_xxx python3 bounty-radar/radar.py

# 同时导出原始结果
python3 bounty-radar/radar.py --json /tmp/bounties.json
```

输出按 **winnability(可赢度)** 排序:
- 🟢 score≥60 — 好机会(FRESH + 有钱)
- 🟡 score≥30 — 可看
- 🔴 — 被刷爆/低价值

打分逻辑见 `radar.py:winnability()`:核心是**评论/认领数越少越好** + 金额加成。

> Algora 真实数据需 Full 网络。`radar.py` 里的 `ALGORA_URLS` 是候选端点,
> 首次在 Full 环境里跑时确认/校正实际可用的 API 路径。

## 3. 作战流程(每个候选赏金)

1. **核实可做**:读 issue 全文 + 维护者的认领规则(很多要求先评论 `/attempt` 认领)
2. **查竞争**:已有几个 PR?有没有人已被 assign?有就跳过
3. **克隆 + 复现**:`git clone`,跑测试,定位问题
4. **改 + 自测**:小步改动,补/过测试,符合项目 lint 规范
5. **提 PR**:fork → push 到 fork 分支 → 开 PR,引用 issue(`Fixes #N`),
   按 Algora 要求在 PR/issue 里贴认领指令
6. **盯合并**:回应 review,修 CI(可用 auto-fix 订阅)
7. **登记**:把状态记到 `bounty-radar/log.md`(自己建),便于每小时汇报

## 4. 每小时汇报内容

- 新出现的 FRESH 赏金(🟢)
- 在做的赏金状态(已提 PR / 等 review / CI 状态)
- 需要你拍板的事(认领规则模糊、改动较大、要收款授权)→ 同时推送通知

## 5. 已知真实线索(2026-06 扫到,需复核时效)

| 来源 | 仓库/平台 | 金额 | 技术栈 |
|---|---|---|---|
| 列表 | rudderlabs/rudder-server | $2,000/个 | Go / TS |
| 列表 | Expensify/App | $250–500/个 | JS / React Native |
| 列表 | tscircuit（量大、对新人友好）| $5–300/个 | TS / React |
| 列表 | BusKill | $2,340 | Python |
| 聚合 | bountyboard.dev | $10–5,000 | 多样 |

> 这些是入口,具体当前开放的 issue 以 `radar.py` + Algora 实时结果为准。
