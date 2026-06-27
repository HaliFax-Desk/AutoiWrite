"""
Release 构建脚本 — 一键打包 AutoiWrite 为可分发目录

用法： python build_release.py

输出目录： release/AutoiWrite_v1.0/
  ├── AutoiWrite.exe         # 主程序
  ├── config/
  │   └── config.json        # 默认配置模板
  └── 使用说明.txt            # 快速入门
"""
import os
import sys
import shutil
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
RELEASE = os.path.join(ROOT, "release", "AutoiWrite_v1.0")


def step(msg):
    print(f"\n>>> {msg}")


def main():
    # 1. PyInstaller 打包
    step("Step 1/4: PyInstaller 打包...")
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "AutoiWrite.spec", "--clean", "--noconfirm"],
        cwd=ROOT, check=True
    )

    # 2. 创建 release 目录
    step("Step 2/4: 创建 release 目录...")
    if os.path.exists(RELEASE):
        shutil.rmtree(RELEASE)
    os.makedirs(os.path.join(RELEASE, "config"), exist_ok=True)

    # 3. 复制文件
    step("Step 3/4: 复制文件...")
    shutil.copy2(os.path.join(DIST, "AutoiWrite.exe"), os.path.join(RELEASE, "AutoiWrite.exe"))

    # 默认 config.json（占位符模板）
    import json
    default_config = {
        "cookie": "SSOExpireTime=0; Y1vJ4IdorMglXdNk=\"\"; AFsyuFERGolRTTwfegrggT=; iWSsiD=\"\"; sajssdk_2015_cross_new_user=1",
        "userId": 0,
        "deepseek_api_key": "sk-YOUR_API_KEY",
        "class_task": False,
        "myself_task": True
    }
    with open(os.path.join(RELEASE, "config", "config.json"), "w", encoding="utf-8") as f:
        json.dump(default_config, f, indent=2, ensure_ascii=False)

    # 使用说明
    readme = """AutoiWrite v1.0 — iWrite 自动写作工具
=======================================

【安装与运行】
  无需安装 Python 环境，直接双击 AutoiWrite.exe 即可运行。

【配置账户】
  1. 启动程序后，点击 账户 → Unipus账户
  2. 切换到"一键获取"标签页
  3. 点击"复制代码"→ 浏览器 F12 Console 粘贴回车
  4. 回来点"粘贴结果"→ 点"应用"

【配置 AI】
  账户 → 模型账户 → 填入 DeepSeek API Key
  获取地址：https://platform.deepseek.com/api_keys

【提交作业】
  任务 → 所有作业 → 点击作业右侧"提交"按钮

【注意事项】
  - Cookie 有效期约 48 小时，过期需重新配置
  - iWSsiD 的值必须带双引号（程序自动处理）
  - 首次运行会在 config/ 目录下生成默认配置文件

  开发者：Zhovice  联系：zhovices@outlook.com
"""
    with open(os.path.join(RELEASE, "使用说明.txt"), "w", encoding="utf-8") as f:
        f.write(readme)

    # 4. 清理临时文件
    step("Step 4/4: 清理...")
    shutil.rmtree(os.path.join(ROOT, "build"), ignore_errors=True)

    # 显示结果
    exe_size = os.path.getsize(os.path.join(RELEASE, "AutoiWrite.exe")) / (1024 * 1024)
    print(f"\n✅ Release 构建完成！")
    print(f"   输出目录： {RELEASE}")
    print(f"   AutoiWrite.exe: {exe_size:.1f} MB")
    print(f"\n   将 release/AutoiWrite_v1.0/ 文件夹打包成 ZIP 即可分发。")


if __name__ == "__main__":
    main()
