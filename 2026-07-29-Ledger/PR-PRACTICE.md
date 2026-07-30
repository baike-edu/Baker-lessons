# Pull Request 小练习

## 任务

不要直接修改 `main`。请在自己的分支中新增一份交易样例，验证程序能够读取它，然后通过 Pull Request 把改动提交回来。

## 1. 创建自己的分支

先确保你在项目根目录，并把 `<your-name>` 替换成你的英文名或 GitHub 用户名：

```bash
git switch main
git pull
git switch -c practice/<your-name>-transaction
```

例如：

```bash
git switch -c practice/baker-transaction
```

## 2. 完成一个小改动

在 `2026-07-29-Ledger/examples/` 中创建文件：

```text
<your-name>_transaction.txt
```

文件中写一笔系统支持的交易，但不要照抄已有样例。可以选择以下一种：

- 创始人投入现金
- 用现金购买设备
- 从银行借款
- 支付利息
- 计提折旧

示例格式（请自行修改日期和金额）：

```text
2026-07-30 创始人投入现金 12000
```

## 3. 运行并检查

```bash
cd 2026-07-29-Ledger
python3 starter.py examples/<your-name>_transaction.txt
```

检查输出中：

- `status` 是 `ready`；
- `transactions` 中有且只有一笔交易；
- `source_text`、交易类型和金额与你的输入一致。

## 4. Commit 并推送分支

回到项目根目录后执行：

```bash
git status
git add 2026-07-29-Ledger/examples/<your-name>_transaction.txt
git commit -m "Add <your-name> transaction example"
git push -u origin practice/<your-name>-transaction
```

## 5. 创建 Pull Request

在 GitHub 中创建 Pull Request：

- base branch: `main`
- compare branch: `practice/<your-name>-transaction`
- 标题：`Add <your-name> transaction example`
- 描述：说明你添加了哪类交易，以及本地运行结果

先不要自己合并。请邀请老师 Review，并根据 Review 意见继续在同一个分支修改和 push。Pull Request 会自动更新。

## 完成标准

- 改动来自个人分支，而不是 `main`；
- Pull Request 只包含自己的交易样例文件；
- 程序运行结果符合第 3 步的要求；
- 至少完成一次 Review 后再合并。
