# 渠契 · 灌区轮灌水权互换

为模拟客户南埠渠务合作社登记换班水票、核算交割水量并签发可追溯的水权分录。

## 业务场景

南埠渠务合作社有 2 条支渠和 4 名片区农户代表。调度员接收纸本轮灌计划、闸门开度和上游水尺读数。过去他需要在表格和纸票间手工校对所属支渠、估计交换后的保留水量、寻找两户签回的独立凭证。水尾地块的保留量较紧，重复占用同一班次也会导致实际派水单失效。渠契将原所属、调度中转和签审后的受让关系留在同一份契约中，供后续渠务值班员按签审后的名册登记。服务使用合成量测及虚构契约，签发动作只写台账。

| 账号 | 角色 | 典型操作 |
|---|---|---|
| `operator@demo.local` | operator | 建班次、登记历史量测、草拟契约、登记纸本书面意见、刷新估算 |
| `reviewer@demo.local` | reviewer | 查看量测、刷新估算、审签或拒签 |
| `viewer@demo.local` | viewer | 查受让后的时段与签发记录 |

演示账号密码均为 `Demo-Repair-2026`。

## 一轮换班

1. 2027-06-18 07:05，调度员查 `NAN-01`。北埂稻田 `TURN-A` 从 08:00 到 08:45，河坪豆田 `TURN-B` 从 09:00 到 09:40。
2. 07:08，调度员登记 `SWAP-AB`，原来的两张时段水票继续有效。
3. 07:14，北埂代表签回 `北埂水票-20270618`，河坪代表签回 `河坪水票-20270618`。
4. 07:18，计算进程从同渠 54 笔历史量测拟合开度、水头与开度乘水头三个输入。换算两班水量，核查末段留出的 MAE 与中位数基线。
5. 07:24，调度员补录 `晚归纸本量水票-055`。审签岗发现估算的样本摘要过期，刷新到 55 笔。
6. 07:30，复核岗用 `签审簿-AB-001` 签发。北埂受让 `TURN-B`，河坪受让 `TURN-A`，两户过账体积的合计保持 256 m³。
7. 07:32，业主读取已发布水权流水。值班员查新的站闸时段受让人。
8. 07:35，水尾试验田提出以 `TURN-C` 换 `TURN-E`。其初始 93 m³、保留 89 m³。交换后预计低于底线，复核岗以 `保留量拒签簿-CE-001` 登记拒签，两班维持原派水关系。

## 启动和访问

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

- 网关 API 和 [OpenAPI 操作页](http://localhost:18540/docs) 监听 `127.0.0.1:18540`。
- FastAPI 直连地址为 `127.0.0.1:19540`，PostgreSQL 宿主端口为 `18040`。
- 可通过 `/api/auth/login` 用 demo 账号换取 JWT。在 Swagger 的 Authorize 中提供 token，或在请求头使用 `Authorization: Bearer <token>`。
- `GET /api/ready` 验证 API、数据库、Redis 与工作进程心跳。用 `docker compose down` 停止场景并保留数据。

| 接口 | 操作 |
|---|---|
| `GET /api/canals/{canal_code}/turns` | 查看原派水和当前受让班次 |
| `POST /api/canals/turns` | 登记同支渠内无冲突的闸门时段 |
| `GET /api/canals/{canal_code}/plots` | 内部查授权体积、保留底线和即时余额 |
| `GET /api/gauges/{canal_code}/observations` 和 `POST /api/gauges/observations` | 查同渠历史量测及补录量水票 |
| `POST /api/exchanges` 和 `POST /api/exchanges/{code}/consents` | 草拟契约并将回执绑定到该契约的当事地块 |
| `POST /api/canals/{canal_code}/trial-releases` | 同渠每日一单：从待换班次挑一个开度试放，返回试放单与计算作业 |
| `POST /api/exchanges/{code}/forecast` 和 `GET /api/jobs/{job_id}` | 请求最新量水估算、查询样本摘要和测试误差 |
| `POST /api/exchanges/{code}/review` | 审签或拒签，签发时一并写两条守恒分录 |
| `GET /api/exchanges/{code}` | 查内部契约档案或已签发的公共分录 |

## 量水估算

历史读数按量测时间排序。按时间用前 80% 拟合，其余作为留出集。标准化在每次拟合内部完成。Elastic Net 的 `alpha` 为 0.025、L1 比例为 0.45。对照基线以训练流量中位数预测留出集，签发时要求模型 MAE 不高于对照。最后用该支渠两班开始前的全部合格量测重拟合，按“预测流量（L/s）乘班次秒数除以 1000”得可交换立方米，四舍五入到 0.01。少于 20 笔、任一原始维度少于三种读数、班次数据越过训练列值范围或重新补录使队列结果过期都会阻止使用旧估算。结果含训练样本 SHA-256 和各特征标准化后的系数。

## 试放单

同渠每天开闸前只够试放一次：同一支渠在同一自然日只能登记一张试放单。调度员或审签岗刷新估算时，系统从待换班次（仍处于草拟阶段契约的两个班次）里挑出能让最多地块判清余量的开度登记试放单；地块数相同再比覆盖的契约数，仍相同取较小开度。两岗同时提交只领到同一张试放单，领单后不改开度——重复提交返回已登记的开度与作业号。

计算作业按执行时同渠全部合格量测拟合，迟到的量测记录归原单。作业结果含留出期流量误差（`holdout_mae_lps`）与对照基线，并逐地块给出预计余额、与保留量的差额及误差带：差额绝对值大于误差带视为判清，可据此说明选该开度能帮哪些地块判清余量。试放单只用于判清余量，不替代契约签发前的交割预测；迟到的量测使样本摘要过期时，受影响的草约仍须先用实测重算再签，已签契约仍按原水量交割。

## 开发和配置

| 组件 | 职责 |
|---|---|
| Python 3.11、FastAPI、Pydantic | JWT 登录、接口参数约束、契约与回执动作 |
| scikit-learn、NumPy | 水尺流量回归与计算诊断 |
| PostgreSQL 16 | 量测、轮灌簿、契约、两笔分录及持久工作队列 |
| Redis 7 | 登录限流、就绪检查 |
| Nginx | API 入口和回环地址代理 |

`backend/domain` 按闸门名册、量测、换班及交割分工，`backend/migrations` 维护关系约束，`backend/foundation` 维护认证、事务和 worker 作业。可改 .env 中的 `COMPOSE_PROJECT_NAME`、`GATEWAY_PORT`、`BACKEND_PORT`、`DB_PORT`、`DB_PASSWORD`、`JWT_SECRET`、`SEED_DEMO`。共享环境应关闭演示 seed 并设置新密钥。宿主机运行独立 API 时，安装 `backend/requirements.txt`，设置本机可达的 `DATABASE_URL`、`REDIS_URL` 和 `JWT_SECRET` 后，在 backend 目录启动 `uvicorn app:app` 与 `python -m worker`。worker 需对 `/var/lib/workbench` 有写权限。迁移随 API 启动执行。

枚举中，`operator/reviewer/viewer` 声明在 `foundation/auth.py` 和 `000_foundation.sql`。`draft/signed/refused` 存在于 `140_turn_exchange.sql`、`exchange_agreement.py`、`exchange_review.py`。`accepted/declined` 声明在 `exchange_forms.py`、`140_turn_exchange.sql`，并由 `party_consents.py` 验证。审签输入 `sign/refuse` 在 `exchange_forms.py` 定义。试放单结构声明在 `180_trial_release.sql` 与 `domain/trial_release.py`。

许可证见 [LICENSE](LICENSE)。
